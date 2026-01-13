> **[← Back to Main README](../../README.md)**

# Whisplay Client (Audio & Display)

Python clients for controlling the Whisplay HAT's display, buttons, LEDs, and audio.

## Overview

The Whisplay system consists of two separate TCP servers on the Pi:
1.  **Display Server (Port 8767)**: Handles LCD screen, RGB LED, Backlight, and Button events.
2.  **Audio Server (Port 8768)**: Handles WAV playback and Text-to-Speech (TTS).

This module provides two client classes to interact with these servers.

## Files

- **`display_client.py`** - Client for drawing to screen and controlling LEDs.
- **`audio_client.py`** - Client for playing audio and performing TTS.
- **`ui.py`** - Interactive dashboard to test all features.

## Quick Start

### Interactive UI

Run the comprehensive UI to control all Whisplay features:

```bash
cd backend
python -m whisplay.ui
```

## Usage: Display Client

The `DisplayClient` allows you to draw text, images, and fill colors.

```python
from whisplay.display_client import DisplayClient
import time

# Connect to Display Server
client = DisplayClient("10.12.194.1")
client.connect()

# 1. Fill Screen (Red)
# Colors are RGB565 format (0xF800 = Red, 0x07E0 = Green, 0x001F = Blue)
client.fill(0xF800)
time.sleep(1)

# 2. Write Text
client.write(["Hello World", "From Python"], font_size=30, fg=0xFFFF, bg=0x0000)

# 3. Control G/B LED (Red is used by System)
client.rgb(0, 255, 0)  # Green
time.sleep(0.5)
client.rgb(0, 0, 255)  # Blue

# 4. Handle Button Events
def on_press():
    print("Button Pressed!")
    client.write("Button Pressed!")

client.on_button_press(on_press)

# Keep script running to receive events
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    pass

client.disconnect()
```

### Context Manager
You can use it as a context manager to auto-connect/disconnect:

```python
with DisplayClient("10.12.194.1") as disp:
    disp.write("Hello")
```

## Usage: Audio Client

The `AudioClient` handles sound. Note that for TTS, the processing happens on your computer (using macOS `say` or `pyttsx3`), and the resulting audio is sent to the Pi.

```python
from whisplay.audio_client import AudioClient

client = AudioClient("10.12.194.1")
client.connect()

# 1. Text to Speech
# This generates audio locally and streams it to the Pi
client.speak("System online. ready to sensing.")

# 2. Play WAV file
# client.play_file("alert.wav")

# 3. Set Volume (0-100)
client.volume(80)

client.disconnect()
```

## API Reference

### DisplayClient
`from whisplay.display_client import DisplayClient`

*   **`connect()` / `disconnect()`**: Manage connection.
*   **`fill(color_rgb565)`**: Fill screen with solid color.
*   **`write(lines, font_size=20, fg=0xFFFF, bg=0x0000)`**: Draw text. `lines` can be a list of strings.
*   **`image(rgb565_data)`**: Draw a raw RGB565 bytes image (240x280).
*   **`rgb(r, g, b)`**: Set main LED color (0-255).
*   **`backlight(0-100)`**: Set screen brightness.
*   **`on_button_press(callback)`**: Register button press handler.
*   **`on_button_release(callback)`**: Register button release handler.

### AudioClient
`from whisplay.audio_client import AudioClient`

*   **`connect()` / `disconnect()`**: Manage connection.
*   **`speak(text)`**: Convert text to speech and play.
*   **`play_file(path)`**: Play a local .wav file.
*   **`play(bytes)`**: Play raw WAV data bytes.
*   **`volume(0-100)`**: Set hardware volume.
*   **`stop()`**: Stop current playback.

## Troubleshooting

- **Server Timeout**: Ensure `display_server` and `audio_server` are running.
- **Audio not playing**:
    - Check volume: `client.volume(100)`
    - Check hardware switch on the HAT (if applicable).
    - Run `aplay -l` on Pi to verify `wm8960-soundcard` is detected.
