#!/usr/bin/env python3
"""
Display Server - TCP server for Whisplay LCD, RGB LED, backlight, and button
Runs on Raspberry Pi, accepts one client at a time
"""

import socket
import json
import signal
import time
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'Driver'))
from WhisPlay import WhisPlayBoard

DEFAULT_PORT = 8767


class DisplayServer:
    def __init__(self, port=DEFAULT_PORT):
        self.port = port
        self.running = True
        self.board = None
        self.client_sock = None
        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

    def _shutdown(self, *_):
        print("\nShutting down...")
        self.running = False

    def _init_board(self):
        """Initialize display board (lazy, on first client connect)"""
        if self.board is None:
            print("Initializing WhisPlay board...")
            try:
                self.board = WhisPlayBoard()
                self.board.set_backlight(50)
                self.board.set_rgb(0, 0, 0)  # Turn off RGB LED
                # Show startup message
                self._show_startup_message()
                print("Board ready")
            except Exception as e:
                print(f"FATAL: Failed to initialize board: {e}")
                import sys
                sys.exit(1)  # Exit so systemd can restart us

    def _show_startup_message(self):
        """Display startup message so user knows server is running"""
        try:
            self._render_text(
                lines=["Whisplay", "Server Ready", "", "Waiting for", "connection..."],
                font_size=24,
                fg=0xFFFF,
                bg=0x001F  # Blue background
            )
        except Exception as e:
            print(f"Warning: Could not show startup message: {e}")

    def _send_event(self, event_type, state):
        """Push event to connected client"""
        if self.client_sock:
            try:
                msg = json.dumps({"event": event_type, "state": state, "ts": int(time.time() * 1000)}) + "\n"
                self.client_sock.send(msg.encode())
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass  # Client disconnected, will be handled in main loop

    def _on_button_press(self):
        self._send_event("BUTTON", "PRESSED")

    def _on_button_release(self):
        self._send_event("BUTTON", "RELEASED")

    def _render_text(self, lines, font_size, fg_color, bg_color):
        """Render text lines to RGB565 pixel data using PIL"""
        from PIL import Image, ImageDraw, ImageFont

        width, height = self.board.LCD_WIDTH, self.board.LCD_HEIGHT

        # Convert RGB565 to RGB
        def rgb565_to_rgb(c):
            return ((c >> 11) << 3, ((c >> 5) & 0x3F) << 2, (c & 0x1F) << 3)

        fg_rgb = rgb565_to_rgb(fg_color)
        bg_rgb = rgb565_to_rgb(bg_color)

        # Create image
        img = Image.new("RGB", (width, height), bg_rgb)
        draw = ImageDraw.Draw(img)

        # Try to load a font
        font = None
        font_paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
        ]
        for path in font_paths:
            try:
                font = ImageFont.truetype(path, font_size)
                break
            except (IOError, OSError):
                continue

        if font is None:
            font = ImageFont.load_default()

        # Draw text lines
        y = 5
        for line in lines:
            draw.text((5, y), line, font=font, fill=fg_rgb)
            y += font_size + 4

        # Convert to RGB565
        pixel_data = []
        for py in range(height):
            for px in range(width):
                r, g, b = img.getpixel((px, py))
                rgb565 = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
                pixel_data.extend([(rgb565 >> 8) & 0xFF, rgb565 & 0xFF])

        return pixel_data

    def _handle_command(self, cmd):
        """Process a single command, return response dict"""
        try:
            action = cmd.get("cmd", "").upper()

            if action == "FILL":
                color = cmd.get("color", 0)
                self.board.fill_screen(color)
                return {"ok": True}

            elif action == "WRITE":
                lines = cmd.get("lines", [])
                font_size = cmd.get("font_size", 20)
                fg_color = cmd.get("fg", 0xFFFF)  # White default
                bg_color = cmd.get("bg", 0x0000)  # Black default
                
                pixel_data = self._render_text(lines, font_size, fg_color, bg_color)
                self.board.draw_image(0, 0, self.board.LCD_WIDTH, self.board.LCD_HEIGHT, pixel_data)
                return {"ok": True}

            elif action == "IMAGE":
                import base64
                data = base64.b64decode(cmd.get("data", ""))
                self.board.draw_image(0, 0, self.board.LCD_WIDTH, self.board.LCD_HEIGHT, list(data))
                return {"ok": True}

            elif action == "RGB":
                self.board.set_rgb(cmd.get("r", 0), cmd.get("g", 0), cmd.get("b", 0))
                return {"ok": True}

            elif action == "RGB_FADE":
                self.board.set_rgb_fade(cmd.get("r", 0), cmd.get("g", 0), cmd.get("b", 0), cmd.get("duration", 100))
                return {"ok": True}

            elif action == "BACKLIGHT":
                self.board.set_backlight(cmd.get("value", 50))
                return {"ok": True}

            elif action == "STATUS":
                return {"ok": True, "backlight": self.board.backlight_mode, "button": self.board.button_pressed()}

            elif action == "DISCONNECT":
                return {"ok": True, "disconnect": True}

            else:
                return {"ok": False, "error": f"Unknown command: {action}"}

        except Exception as e:
            return {"ok": False, "error": str(e)}

    def _handle_client(self, client_sock, addr):
        """Handle a single client connection"""
        self.client_sock = client_sock
        print(f"Client connected: {addr[0]}:{addr[1]}")

        # Enable button callbacks
        self.board.on_button_press(self._on_button_press)
        self.board.on_button_release(self._on_button_release)

        # Send welcome
        client_sock.send(b'{"ok": true, "msg": "Display server ready"}\n')
        client_sock.settimeout(0.1)

        buffer = ""
        try:
            while self.running:
                try:
                    data = client_sock.recv(65536)
                    if not data:
                        print(f"Client {addr[0]} disconnected (connection closed)")
                        break

                    buffer += data.decode()

                    # Process complete JSON lines
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        if not line.strip():
                            continue

                        try:
                            cmd = json.loads(line)
                        except json.JSONDecodeError as e:
                            resp = {"ok": False, "error": f"Invalid JSON: {e}"}
                            client_sock.send((json.dumps(resp) + "\n").encode())
                            continue

                        resp = self._handle_command(cmd)
                        client_sock.send((json.dumps(resp) + "\n").encode())

                        if resp.get("disconnect"):
                            print(f"Client {addr[0]} requested disconnect")
                            return

                except socket.timeout:
                    continue

        except ConnectionResetError:
            print(f"Client {addr[0]} disconnected (connection reset)")
        except BrokenPipeError:
            print(f"Client {addr[0]} disconnected (broken pipe)")
        except Exception as e:
            print(f"Client {addr[0]} error: {e}")
        finally:
            self.client_sock = None
            self.board.on_button_press(None)
            self.board.on_button_release(None)
            client_sock.close()

    def run(self):
        """Main server loop"""
        self._init_board()

        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("0.0.0.0", self.port))
        server_sock.listen(1)
        server_sock.settimeout(1.0)

        print(f"Display server listening on port {self.port}")
        print("Waiting for client...")

        try:
            while self.running:
                try:
                    client_sock, addr = server_sock.accept()
                    self._handle_client(client_sock, addr)
                    print("Waiting for client...")
                except socket.timeout:
                    continue
        finally:
            server_sock.close()
            if self.board:
                self.board.cleanup()
            print("Server stopped")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Whisplay Display Server")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Server port (default: {DEFAULT_PORT})")
    args = parser.parse_args()

    DisplayServer(port=args.port).run()
