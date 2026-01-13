# Whisplay Server

TCP servers for remote control of Whisplay display and audio.

## Servers (Run on Raspberry Pi)

### Display Server (port 8767)
Controls LCD display, RGB LED, backlight, and sends button events.

```bash
python3 display_server.py [--port 8767]
```

### Audio Server (port 8768)
Plays WAV audio through WM8960 speaker.

```bash
python3 audio_server.py [--port 8768]
```

### Install as System Services (Auto-start)

To run servers automatically on boot:

```bash
# Copy service files
sudo cp whisplay-display.service /etc/systemd/system/
sudo cp whisplay-audio.service /etc/systemd/system/

# Enable and start services
sudo systemctl daemon-reload
sudo systemctl enable whisplay-display whisplay-audio
sudo systemctl start whisplay-display whisplay-audio

# Check status
sudo systemctl status whisplay-display whisplay-audio

# View logs
journalctl -u whisplay-display -f
journalctl -u whisplay-audio -f
```

Services will auto-restart on failure.

## Protocol

Both servers use JSON over TCP. Send commands as JSON + newline, receive JSON response.

### Display Commands

| Command | Example | Description |
|---------|---------|-------------|
| FILL | `{"cmd": "FILL", "color": 63488}` | Fill screen with RGB565 color |
| WRITE | `{"cmd": "WRITE", "lines": ["Hello"], "font_size": 24, "fg": 65535, "bg": 0}` | Write text with font size, foreground and background colors |
| IMAGE | `{"cmd": "IMAGE", "data": "<base64>"}` | Display RGB565 image (240x280) |
| RGB | `{"cmd": "RGB", "r": 255, "g": 0, "b": 0}` | Set RGB LED (Note: R channel may not work on some boards) |
| RGB_FADE | `{"cmd": "RGB_FADE", "r": 0, "g": 255, "b": 0, "duration": 100}` | Fade LED |
| BACKLIGHT | `{"cmd": "BACKLIGHT", "value": 50}` | Set backlight (0-100) |
| STATUS | `{"cmd": "STATUS"}` | Get status |
| DISCONNECT | `{"cmd": "DISCONNECT"}` | Disconnect |

### Button Events (automatic)
When connected, server pushes button events:
```json
{"event": "BUTTON", "state": "PRESSED", "ts": 1736735000000}
{"event": "BUTTON", "state": "RELEASED", "ts": 1736735000100}
```

### Audio Commands

| Command | Example | Description |
|---------|---------|-------------|
| PLAY | `{"cmd": "PLAY", "data": "<base64>"}` | Play base64 WAV audio (16-bit PCM) |
| VOLUME | `{"cmd": "VOLUME", "value": 80}` | Set volume (0-100, maps to hardware 95-127) |
| STOP | `{"cmd": "STOP"}` | Stop playback |
| STATUS | `{"cmd": "STATUS"}` | Get playback status |
| DISCONNECT | `{"cmd": "DISCONNECT"}` | Disconnect |

## Client Library

See `backend/display/` for Python client.

### Requirements
```bash
pip install pyttsx3 soundfile  # For TTS
```

### Usage

```python
from display_client import DisplayClient
from audio_client import AudioClient

# Display
with DisplayClient("raspberrypi.local") as display:
    display.fill(0xF800)  # Red screen
    display.write("Hello", font_size=24, fg=0xFFFF, bg=0x0000)  # White text on black
    display.rgb(0, 255, 0)  # Green LED
    display.backlight(80)
    display.on_button_press(lambda: print("Pressed!"))

# Audio
with AudioClient("raspberrypi.local") as audio:
    audio.speak("Hello world")  # TTS (macOS only via 'say' command)
    audio.play_file("audio.wav")  # Play WAV file
    audio.volume(80)
```

### Platform Notes

- **TTS**: Uses macOS `say` command. Other platforms use pyttsx3 (experimental).
- **WAV Playback**: Works on all platforms - converts and sends 16-bit PCM WAV to Pi.

## Demo UI

```bash
cd backend
python -m display.ui
```

Provides interactive controls for all display and audio features.
