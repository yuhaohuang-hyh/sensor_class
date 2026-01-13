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

## Protocol

Both servers use JSON over TCP. Send commands as JSON + newline, receive JSON response.

### Display Commands

| Command | Example | Description |
|---------|---------|-------------|
| FILL | `{"cmd": "FILL", "color": 63488}` | Fill screen with RGB565 color |
| WRITE | `{"cmd": "WRITE", "lines": ["Hello"], "font_size": 24}` | Write text (optional: fg, bg colors) |
| IMAGE | `{"cmd": "IMAGE", "data": "<base64>"}` | Display RGB565 image (240x280) |
| RGB | `{"cmd": "RGB", "r": 255, "g": 0, "b": 0}` | Set RGB LED |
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
| PLAY | `{"cmd": "PLAY", "data": "<base64>"}` | Play base64 WAV audio |
| VOLUME | `{"cmd": "VOLUME", "value": 80}` | Set volume (0-100) |
| STOP | `{"cmd": "STOP"}` | Stop playback |
| STATUS | `{"cmd": "STATUS"}` | Get playback status |
| DISCONNECT | `{"cmd": "DISCONNECT"}` | Disconnect |

## Client Library

See `backend/display/` for Python client:

```python
from display_client import DisplayClient
from audio_client import AudioClient

# Display
with DisplayClient("raspberrypi.local") as display:
    display.fill(0xF800)  # Red
    display.rgb(0, 255, 0)  # Green LED
    display.on_button_press(lambda: print("Pressed!"))

# Audio
with AudioClient("raspberrypi.local") as audio:
    audio.speak("Hello world")  # TTS (runs locally, plays on Pi)
    audio.volume(80)
```

## Demo UI

```bash
cd backend/display
python3 ui.py raspberrypi.local
```
