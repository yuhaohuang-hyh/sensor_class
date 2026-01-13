"""
Whisplay Audio Client - Connect to audio server on Raspberry Pi
Cross-platform: TTS runs locally, sends WAV to Pi
"""

import socket
import json
import base64
import io


class AudioClient:
    """Client for Whisplay audio server"""

    def __init__(self, host, port=8768):
        self.host = host
        self.port = port
        self.sock = None

    def connect(self):
        """Connect to audio server"""
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(5.0)
        try:
            self.sock.connect((self.host, self.port))
        except ConnectionRefusedError:
            raise ConnectionError(f"Audio server not running at {self.host}:{self.port}")
        except socket.timeout:
            raise ConnectionError(f"Connection to {self.host}:{self.port} timed out")

        # Read welcome message
        resp = self._read_response()
        if not resp.get("ok"):
            raise ConnectionError(f"Server rejected connection: {resp.get('error', 'Unknown')}")

        return self

    def disconnect(self):
        """Disconnect from server"""
        if self.sock:
            try:
                self._send_cmd({"cmd": "DISCONNECT"})
            except:
                pass
            self.sock.close()
            self.sock = None

    def _send_cmd(self, cmd):
        """Send command and return response"""
        cmd_name = cmd.get("cmd", "?")
        msg = json.dumps(cmd) + "\n"
        msg_bytes = msg.encode()
        print(f"[Audio] Sending: {cmd_name} ({len(msg_bytes)} bytes)")
        try:
            self.sock.settimeout(30.0)  # Long timeout for large audio
            self.sock.sendall(msg_bytes)  # sendall ensures all data is sent
            resp = self._read_response()
            print(f"[Audio] Response: {resp.get('ok', False)}")
            return resp
        except socket.timeout:
            print(f"[Audio] Timeout on {cmd_name}")
            return {"ok": False, "error": "timeout"}
        except (ConnectionResetError, BrokenPipeError, OSError) as e:
            print(f"[Audio] Connection error: {e}")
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

    def play(self, wav_data):
        """Play WAV audio data (bytes)"""
        b64 = base64.b64encode(wav_data).decode()
        return self._send_cmd({"cmd": "PLAY", "data": b64})

    def play_file(self, wav_path):
        """Play WAV file from local path"""
        with open(wav_path, "rb") as f:
            return self.play(f.read())

    def speak(self, text, rate=150):
        """
        Text-to-speech: convert text to audio locally and play on Pi.
        Requires pyttsx3: pip install pyttsx3
        """
        try:
            import pyttsx3
        except ImportError:
            raise RuntimeError("pyttsx3 not installed. Run: pip install pyttsx3")

        # Generate WAV in memory
        engine = pyttsx3.init()
        engine.setProperty("rate", rate)

        # Save to temp file (pyttsx3 doesn't support memory streams well)
        import tempfile
        import os
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name

        try:
            engine.save_to_file(text, temp_path)
            engine.runAndWait()

            with open(temp_path, "rb") as f:
                wav_data = f.read()

            return self.play(wav_data)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def volume(self, value):
        """Set speaker volume (0-100)"""
        return self._send_cmd({"cmd": "VOLUME", "value": value})

    def stop(self):
        """Stop any playing audio"""
        return self._send_cmd({"cmd": "STOP"})

    def status(self):
        """Get playback status"""
        return self._send_cmd({"cmd": "STATUS"})

    def __enter__(self):
        return self.connect()

    def __exit__(self, *_):
        self.disconnect()
