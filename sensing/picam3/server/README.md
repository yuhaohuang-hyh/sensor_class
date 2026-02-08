> **[← Back to Main README](../../../README.md)**

# Camera TCP Streaming Server

A minimal, high-performance TCP server for streaming H.264 video from Raspberry Pi Camera using libcamera.

- **Always-running camera** - Camera starts once at server init and runs continuously
- **Hardware H.264 encoding** - Uses Pi's built-in video encoder (minimal CPU usage)
- **Simple TCP protocol** - Command-based API (START, STOP, DISCONNECT)
- **Backpressure handling** - Non-blocking send with frame dropping prevents memory issues
- **Fixed configuration** - 640x480 @ 15fps for maximum reliability
- **Single client** - Simple design for one client connection at a time

## Architecture

### Always-Running Design

```
Server Start
    ↓
rpicam-vid starts (640x480 @ 15fps)
    ↓
Captures continuously
    ↓
┌───────────────┬───────────────┐
│ No Client     │ Client Connected
│ (discard)     │ (forward on START)
└───────────────┴───────────────┘
    ↓                   ↓
[Dropped]          TCP Stream (H.264)
                        ↓
                   Python Client
                        ↓
                   PyAV Decoder
                        ↓
                   NumPy Frames
```

**Key Points:**
- Camera runs from server start to shutdown
- Frames discarded when no client is streaming
- START/STOP commands control forwarding, not camera
- Much more reliable than start/stop approach

## Dependencies

### Raspberry Pi Zero 2W

```bash
# Install libcamera-apps (includes rpicam-vid)
sudo apt update
sudo apt install libcamera-apps

# Verify camera is connected
rpicam-hello --list-cameras
# or
rpicam-vid --version
```

**Note:** The server uses `rpicam-vid` as a subprocess to handle H.264 encoding via hardware encoder. This keeps the code simple while leveraging the full power of libcamera and hardware acceleration.

## Building

From this directory (`sensing/picam3/server/`):

```bash
# Build the server
make

# Install system-wide (optional)
sudo make install
```

The compiled binary will be `camera_server`.

## Running

### Manual Execution

```bash
# Default port (8554)
./camera_server

# Custom port
./camera_server 9000
```

### As a System Service

To run the server automatically on boot:

```bash
# Install the service (copies binary and service file)
sudo make install

# Enable and start
sudo systemctl enable camera_server.service
sudo systemctl start camera_server.service

# Check status
sudo systemctl status camera_server.service

# View logs
sudo journalctl -u camera_server.service -f

# Stop service
sudo systemctl stop camera_server.service

# Disable auto-start
sudo systemctl disable camera_server.service
```

### Uninstall

```bash
sudo make uninstall
```

## Protocol

### Connection

When a client connects, the server responds with:
```
OK
```

### Commands

| Command | Description | Response |
|---------|-------------|----------|
| `START` | Begin forwarding H.264 to client | Raw H.264 NAL units |
| `STOP` | Stop forwarding (camera keeps running) | `OK\n` |
| `DISCONNECT` | Close connection | Connection closes |

### Fixed Configuration

| Parameter | Value | Why Fixed? |
|-----------|-------|------------|
| Resolution | 640x480 | Balanced quality/performance |
| FPS | 15 | Sufficient for CV/ML, low CPU |
| GOP Size | 15 frames | 1-second I-frame interval |
| Codec | H.264 | Hardware accelerated |

## Python Client

See the **[Backend README](../../../backend/README.md)** for the Python client implementation and UI tools.

### Basic Usage

```python
from camera import CameraClient

# Create client (buffer 15 frames = 1 second @ 15fps)
client = CameraClient(buffer_size=15)

# Connect
client.connect("rpi-hostname.local", 8554)

# Start streaming (camera already running at 640x480 @ 15fps)
client.start()

# Get frames (returns NumPy array in BGR format)
frame = client.get_frame(timeout=1.0)  # shape: (480, 640, 3)

# Use with OpenCV
import cv2
cv2.imshow('Camera', frame)
cv2.waitKey(1)

# Stop streaming
client.stop()

# Disconnect
client.disconnect()
```


## Backpressure and Flow Control

The system handles slow consumers gracefully:

### Problem Scenario

Client connects and starts streaming but doesn't call `get_frame()`:
1. Client's frame queue fills up (default: 30 frames)
2. Client stops reading from socket
3. TCP receive buffer fills up
4. Without protection: TCP flow control blocks server → memory pressure

### Solution: Multi-Layer Protection

#### Server Side

```cpp
// Non-blocking send - drop frame if buffer full
int flags = MSG_NOSIGNAL | MSG_DONTWAIT;
int sent = send(client_socket, buffer, len, flags);
if (sent < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
    frames_dropped++;  // Client too slow, drop this frame
}
```

**Effect:** Server never blocks on slow clients. Frames are dropped if client can't keep up.

#### Client Side

```python
# Ring buffer with fixed size (default: 30 frames = 1 second)
try:
    self.frame_queue.put_nowait(frame)
except queue.Full:
    # Drop oldest frame and add newest
    self.frame_queue.get_nowait()
    self.frame_queue.put_nowait(frame)
```

**Effect:** Client memory usage is bounded. Always has the latest frames available.

#### H.264 GOP Structure

- Short GOP (default: 30 frames = 1 second at 30fps)
- I-frame every 30 frames allows quick recovery after drops
- If P-frames are dropped, decoder waits for next I-frame
- Maximum recovery delay: 1 second

## Troubleshooting

### Camera not found

```bash
# Check camera is detected
libcamera-hello --list-cameras

# Enable camera interface
sudo raspi-config
# Interface Options → Camera → Enable
```

### Port already in use

```bash
# Check what's using the port
sudo lsof -i :8554

# Use a different port
./camera_server 9000
```

### Build errors

```bash
# Install missing dependencies
sudo apt update
sudo apt install libcamera-apps build-essential

# Check rpicam-vid is installed
which rpicam-vid
rpicam-vid --version
```

### Poor video quality

```bash
# Higher resolution
CONFIG width=1280 height=720

# Lower latency at cost of quality (more I-frames)
CONFIG gop=15
```
