#!/usr/bin/env python3
"""
Audio Server - TCP server for Whisplay WM8960 speaker
Runs on Raspberry Pi, accepts one client at a time
"""

import socket
import json
import signal
import subprocess
import base64
import tempfile
import os

DEFAULT_PORT = 8768
CARD_NAME = "wm8960soundcard"


class AudioServer:
    def __init__(self, port=DEFAULT_PORT):
        self.port = port
        self.running = True
        self.playback_proc = None
        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

    def _shutdown(self, *_):
        print("\nShutting down...")
        self.running = False
        self._stop_playback()

    def _stop_playback(self):
        """Stop any active playback"""
        if self.playback_proc and self.playback_proc.poll() is None:
            self.playback_proc.terminate()
            self.playback_proc.wait()
            self.playback_proc = None

    def _set_volume(self, value):
        """Set speaker volume (0-100)"""
        # Map 0-100% to hardware range 95-127 (below 95 is silent)
        hw_value = 95 + int(value * 32 / 100)
        try:
            subprocess.run(
                ["amixer", "-D", f"hw:{CARD_NAME}", "sset", "Speaker", str(hw_value)],
                capture_output=True, check=False
            )
            print(f"Volume set to {hw_value} (from {value}%)")
            return True
        except FileNotFoundError:
            print("Error: amixer not found")
            return False

    def _play_wav(self, wav_data):
        """Play WAV data (bytes)"""
        self._stop_playback()

        # Write to temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(wav_data)
            wav_path = f.name

        print(f"Playing WAV: {len(wav_data)} bytes, file: {wav_path}")

        try:
            self.playback_proc = subprocess.Popen(
                ["aplay", "-D", f"plughw:{CARD_NAME}", wav_path],
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
            )
            # Don't wait, but log any immediate errors
            return True
        except FileNotFoundError:
            print("Error: aplay not found")
            os.unlink(wav_path)
            return False

    def _handle_command(self, cmd):
        """Process a single command"""
        try:
            action = cmd.get("cmd", "").upper()

            if action == "PLAY":
                data = base64.b64decode(cmd.get("data", ""))
                if not data:
                    return {"ok": False, "error": "No audio data provided"}
                if self._play_wav(data):
                    return {"ok": True}
                return {"ok": False, "error": "aplay not available"}

            elif action == "VOLUME":
                value = cmd.get("value", 50)
                if not 0 <= value <= 100:
                    return {"ok": False, "error": "Volume must be 0-100"}
                if self._set_volume(value):
                    return {"ok": True}
                return {"ok": False, "error": "amixer not available"}

            elif action == "STOP":
                self._stop_playback()
                return {"ok": True}

            elif action == "STATUS":
                playing = self.playback_proc and self.playback_proc.poll() is None
                return {"ok": True, "playing": playing}

            elif action == "DISCONNECT":
                return {"ok": True, "disconnect": True}

            else:
                return {"ok": False, "error": f"Unknown command: {action}"}

        except Exception as e:
            return {"ok": False, "error": str(e)}

    def _handle_client(self, client_sock, addr):
        """Handle a single client connection"""
        print(f"Client connected: {addr[0]}:{addr[1]}")

        client_sock.send(b'{"ok": true, "msg": "Audio server ready"}\n')
        # Use blocking mode - simpler and reliable for large data
        client_sock.setblocking(True)

        buffer = ""
        try:
            while self.running:
                # Block until data arrives (will be interrupted if socket closes)
                data = client_sock.recv(1048576)
                if not data:
                    print(f"Client {addr[0]} disconnected")
                    break

                buffer += data.decode()

                # Process complete JSON messages (newline-terminated)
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

                    print(f"Command: {cmd.get('cmd', '?')}")
                    resp = self._handle_command(cmd)
                    client_sock.send((json.dumps(resp) + "\n").encode())

                    if resp.get("disconnect"):
                        print(f"Client {addr[0]} requested disconnect")
                        return

        except ConnectionResetError:
            print(f"Client {addr[0]} disconnected (reset)")
        except BrokenPipeError:
            print(f"Client {addr[0]} disconnected (broken pipe)")
        except Exception as e:
            print(f"Client {addr[0]} error: {e}")
        finally:
            self._stop_playback()
            client_sock.close()

    def run(self):
        """Main server loop"""
        # Verify audio card is available
        try:
            result = subprocess.run(
                ["amixer", "-D", f"hw:{CARD_NAME}", "info"],
                capture_output=True, check=True
            )
            print(f"Audio card {CARD_NAME} found")
        except (FileNotFoundError, subprocess.CalledProcessError) as e:
            print(f"FATAL: Audio card {CARD_NAME} not available: {e}")
            import sys
            sys.exit(1)

        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("0.0.0.0", self.port))
        server_sock.listen(1)
        server_sock.settimeout(1.0)

        print(f"Audio server listening on port {self.port}")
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
            print("Server stopped")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Whisplay Audio Server")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Server port (default: {DEFAULT_PORT})")
    args = parser.parse_args()

    AudioServer(port=args.port).run()
