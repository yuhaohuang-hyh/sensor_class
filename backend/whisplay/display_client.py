"""
Whisplay Display Client - Connect to display server on Raspberry Pi
"""

import socket
import json
import threading
import base64


class DisplayClient:
    """Client for Whisplay display server"""

    def __init__(self, host, port=8767):
        self.host = host
        self.port = port
        self.sock = None
        self._listener_thread = None
        self._running = False
        self._button_press_cb = None
        self._button_release_cb = None
        self._lock = threading.Lock()

    def connect(self):
        """Connect to display server"""
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(5.0)
        try:
            self.sock.connect((self.host, self.port))
        except ConnectionRefusedError:
            raise ConnectionError(f"Display server not running at {self.host}:{self.port}")
        except socket.timeout:
            raise ConnectionError(f"Connection to {self.host}:{self.port} timed out")

        # Read welcome message
        resp = self._read_response()
        if not resp.get("ok"):
            raise ConnectionError(f"Server rejected connection: {resp.get('error', 'Unknown')}")

        # Start event listener thread
        self._running = True
        self._listener_thread = threading.Thread(target=self._event_listener, daemon=True)
        self._listener_thread.start()

        return self

    def disconnect(self):
        """Disconnect from server"""
        self._running = False
        if self.sock:
            try:
                self._send_cmd({"cmd": "DISCONNECT"})
            except:
                pass
            self.sock.close()
            self.sock = None

    def _send_cmd(self, cmd):
        """Send command and return response"""
        with self._lock:
            cmd_name = cmd.get("cmd", "?")
            print(f"[Display] Sending: {cmd_name}")
            try:
                msg = json.dumps(cmd) + "\n"
                self.sock.settimeout(5.0)
                self.sock.sendall(msg.encode())  # sendall ensures all data is sent
                resp = self._read_response()
                print(f"[Display] Response: {resp.get('ok', False)}")
                return resp
            except socket.timeout:
                print(f"[Display] Timeout on {cmd_name}")
                return {"ok": False, "error": "timeout"}
            except (ConnectionResetError, BrokenPipeError, OSError) as e:
                print(f"[Display] Connection error: {e}")
                return {"ok": False, "error": str(e)}

    def _read_response(self):
        """Read a single JSON response"""
        buffer = ""
        while "\n" not in buffer:
            data = self.sock.recv(4096)
            if not data:
                raise ConnectionError("Server closed connection")
            buffer += data.decode()
        line, _ = buffer.split("\n", 1)
        return json.loads(line)

    def _event_listener(self):
        """Background thread to receive button events"""
        self.sock.settimeout(0.1)
        buffer = ""
        while self._running:
            try:
                data = self.sock.recv(4096)
                if not data:
                    break
                buffer += data.decode()

                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if not line.strip():
                        continue
                    try:
                        msg = json.loads(line)
                        if msg.get("event") == "BUTTON":
                            state = msg.get("state")
                            if state == "PRESSED" and self._button_press_cb:
                                self._button_press_cb()
                            elif state == "RELEASED" and self._button_release_cb:
                                self._button_release_cb()
                    except json.JSONDecodeError:
                        pass
            except socket.timeout:
                continue
            except (ConnectionResetError, BrokenPipeError, OSError):
                break

    def on_button_press(self, callback):
        """Register callback for button press events"""
        self._button_press_cb = callback

    def on_button_release(self, callback):
        """Register callback for button release events"""
        self._button_release_cb = callback

    # Display commands
    def fill(self, color):
        """Fill screen with RGB565 color (e.g., 0xF800 for red)"""
        return self._send_cmd({"cmd": "FILL", "color": color})

    def write(self, lines, font_size=20, fg=0xFFFF, bg=0x0000):
        """Write text lines to display
        
        Args:
            lines: String (will split by newline) or list of strings
            font_size: Font size in pixels (default 20)
            fg: Foreground color RGB565 (default white 0xFFFF)
            bg: Background color RGB565 (default black 0x0000)
        """
        if isinstance(lines, str):
            lines = lines.split("\n")
        return self._send_cmd({"cmd": "WRITE", "lines": lines, "font_size": font_size, "fg": fg, "bg": bg})

    def image(self, rgb565_data):
        """Display RGB565 image data (bytes, 240x280)"""
        b64 = base64.b64encode(rgb565_data).decode()
        return self._send_cmd({"cmd": "IMAGE", "data": b64})

    def rgb(self, r, g, b):
        """Set RGB LED color (0-255 each)"""
        return self._send_cmd({"cmd": "RGB", "r": r, "g": g, "b": b})

    def rgb_fade(self, r, g, b, duration=100):
        """Fade RGB LED to color over duration_ms"""
        return self._send_cmd({"cmd": "RGB_FADE", "r": r, "g": g, "b": b, "duration": duration})

    def backlight(self, value):
        """Set backlight brightness (0-100)"""
        return self._send_cmd({"cmd": "BACKLIGHT", "value": value})

    def status(self):
        """Get display status"""
        return self._send_cmd({"cmd": "STATUS"})

    def __enter__(self):
        return self.connect()

    def __exit__(self, *_):
        self.disconnect()
