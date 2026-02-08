> **[← Back to Main README](../../../README.md)**

# Whisplay Server

TCP servers for remote control of Whisplay display and audio.

**Features:**
*   **Display Server (8767):** Controls LCD, RGB LED, Backlight, Button.
*   **Audio Server (8768):** Plays WAV audio via WM8960.

## Installation & Running

### 1. Manual Run
```bash
# Display
python3 display_server.py --port 8767

# Audio
python3 audio_server.py --port 8768
```

### 2. Auto-start (Systemd)
To run servers automatically on boot:

```bash
# Copy and enablement
sudo cp display_server.service /etc/systemd/system/
sudo cp audio_server.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable display_server audio_server
sudo systemctl start display_server audio_server
```

## Protocol (JSON over TCP)

### Display Commands (Port 8767)

| Command | Example | Description |
|---------|---------|-------------|
| **FILL** | `{"cmd": "FILL", "color": 63488}` | Fill screen (RGB565) |
| **WRITE** | `{"cmd": "WRITE", "lines": ["Hi"], ...}` | Draw text |
| **IMAGE** | `{"cmd": "IMAGE", "data": "..."}` | Draw Base64 Image |
| **RGB** | `{"cmd": "RGB", "r": 255, ...}` | Set LED Color |

**Events:** Server sends `{"event": "BUTTON", "state": "PRESSED/RELEASED"}` on button action.

### Audio Commands (Port 8768)

| Command | Example | Description |
|---------|---------|-------------|
| **PLAY** | `{"cmd": "PLAY", "data": "..."}` | Play Base64 WAV |
| **VOLUME**| `{"cmd": "VOLUME", "value": 80}` | Set volume (0-100) |
| **STOP** | `{"cmd": "STOP"}` | Stop playback |

## Client Usage

For Python client code and a demo UI, please refer to the **[Backend README](../../../backend/README.md)**.
