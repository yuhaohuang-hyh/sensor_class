# Camera Streaming - Quick Start Guide

## On Raspberry Pi Zero 2W

### 1. Install Dependencies

```bash
sudo apt update
sudo apt install libcamera-apps build-essential
```

### 2. Build and Run Server

```bash
cd ~/rpi-zero-setup/sensing/picam3/server
make
./camera_server
```

Server will start on port 8554.

### 3. (Optional) Install as System Service

```bash
sudo make install
sudo systemctl enable camera_server.service
sudo systemctl start camera_server.service
```

Check status:
```bash
sudo systemctl status camera_server.service
```

## On PC/Backend

### 1. Install Python Dependencies

```bash
cd ~/rpi-zero-setup/backend
uv sync
# or
pip install av opencv-python numpy
```

### 2. Test Connection

```bash
cd backend/camera
python test_connection.py rpi-hostname.local

# Or run specific test
python test_connection.py rpi-hostname.local -t display
```

### 3. Use in Your Code

```python
from backend.camera import CameraClient

# Create and connect
client = CameraClient(buffer_size=30)
client.connect("rpi-hostname.local", 8554)

# Configure (optional)
client.config(fps=30, width=640, height=480)

# Start streaming
client.start()

# Get frames (NumPy arrays in BGR format)
frame = client.get_frame(timeout=1.0)
print(f"Frame shape: {frame.shape}")  # (480, 640, 3)

# Use with OpenCV
import cv2
cv2.imshow('Camera', frame)
cv2.waitKey(1)

# Stop and disconnect
client.stop()
client.disconnect()
```

## Common Issues

**Server won't start:**
```bash
# Check camera is detected
libcamera-hello --list-cameras

# Check port is free
sudo lsof -i :8554
```

**Can't connect from PC:**
```bash
# Test network connectivity
ping rpi-hostname.local

# Try with IP address instead
python test_connection.py 192.168.1.X
```

**Poor performance:**
- Lower resolution: `client.config(width=320, height=240)`
- Lower FPS: `client.config(fps=15)`
- Increase buffer: `CameraClient(buffer_size=60)`

## Architecture Overview

```
Pi Camera → rpicam-vid → H.264 → TCP Server (8554)
                                      ↓
                            PC: TCP Client → PyAV → NumPy
```

## Key Files

- **Server:** `sensing/picam3/server/camera_server.cpp`
- **Client:** `backend/camera/client.py`
- **Tests:** `backend/camera/test_connection.py`
- **Docs:** `sensing/picam3/server/README.md`

## Performance

- **Latency:** 50-100ms end-to-end
- **CPU (Pi):** 5-10% at 640x480@30fps
- **Bandwidth:** ~1-2 Mbps for 640x480@30fps

## Protocol Commands

| Command | Description |
|---------|-------------|
| `CONFIG fps=30 width=640 height=480` | Set parameters before START |
| `START` | Begin H.264 streaming |
| `STOP` | Stop streaming |
| `DISCONNECT` | Close connection |

See full documentation in `sensing/picam3/server/README.md`.

