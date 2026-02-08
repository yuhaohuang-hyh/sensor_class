> **[← Back to Main README](../../../README.md)**

# MoveNet Pose Estimation

Real-time human pose estimation on Raspberry Pi using MoveNet Lightning (TensorFlow Lite).

## Overview

MoveNet is a fast and accurate pose estimation model that detects 17 keypoints of the human body:
- 0: nose, 1: left_eye, 2: right_eye, 3: left_ear, 4: right_ear
- 5: left_shoulder, 6: right_shoulder, 7: left_elbow, 8: right_elbow
- 9: left_wrist, 10: right_wrist, 11: left_hip, 12: right_hip
- 13: left_knee, 14: right_knee, 15: left_ankle, 16: right_ankle

Each keypoint includes (x, y) coordinates (normalized 0-1) and confidence score.

## Requirements

The pose estimation system requires the camera server to be running:
```bash
sudo systemctl start camera_server
```

## Available Demos

### 1. `camera_demo.py` - Live Visualization
Connect to camera server and display pose estimation with skeleton overlay.

```bash
cd movenet/
python3 camera_demo.py --headless
```

**Options:**
- `--model` - Path to TFLite model (default: movenet_lightning_int8.tflite)
- `--ip` - Camera server IP (default: localhost)
- `--port` - Camera server port (default: 8554)
- `--threshold` - Confidence threshold (default: 0.3)
- `--headless` - Run without display
- `--no-fps` - Hide FPS counter

**Controls:**
- `q` - Quit
- `s` - Save screenshot

### 2. `pose_server.py` - Network Streaming Server
Runs pose estimation and streams keypoint data over TCP (like IMU server).

- Camera connection established lazily on first START command
- Pose estimation only runs when actively streaming
- STOP pauses streaming but keeps camera connected (fast resume)
- DISCONNECT releases camera (allows other services to use it)

```bash
cd movenet/
python3 pose_server.py --port 8766
```

**Protocol:**
- Connect to port 8766
- Receive "OK\n" welcome message
- Send "START\n" to connect to camera (first time) and begin pose estimation
- Receive JSON lines with pose keypoints
- Send "STOP\n" to pause pose estimation (camera stays connected)
- Send "START\n" again to resume (no reconnection needed)
- Send "DISCONNECT\n" to release camera and close connection

**JSON Format:**
```json
{
  "ts": 1703721234567,
  "kp": [
    {"i": 0, "x": 0.512, "y": 0.234, "c": 0.95},
    {"i": 5, "x": 0.423, "y": 0.456, "c": 0.87}
  ]
}
```
Where `i` = keypoint index, `x`/`y` = normalized coordinates, `c` = confidence.

**Systemd Service:**
```bash
# Install service
sudo cp movenet/pose_server.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable pose_server
sudo systemctl start pose_server

# Check status
sudo systemctl status pose_server
```

### 3. `whisplay_pose_demo.py` / `whisplay_pose_demo_v2.py`
Advanced demos with WhisPlay audio HAT integration and pose-based interactions.

## Model

Uses **MoveNet Lightning INT8** - quantized for optimal performance on Pi Zero 2W:
- Input: 192x192 RGB image
- Output: 17 keypoints with coordinates and confidence
- Inference time: ~60-100ms on Pi Zero 2W

Download model:
```bash
cd movenet/
python3 download_model.py
```

## Client Example

For a complete client implementation and visualization UI, see the **[Backend README](../../../backend/README.md)**.

Below is a minimal example:
```python
import socket
import json
import time

# Connect to pose server
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect(("raspberrypi.local", 8766))
print(sock.recv(1024).decode())  # "OK"

# Start streaming
sock.send(b"START\n")

# Read pose data for 10 seconds
for i in range(100):
    line = sock.recv(4096).decode()
    data = json.loads(line)
    print(f"Frame {i}: Detected {len(data['kp'])} keypoints")
    time.sleep(0.1)

# Pause streaming (camera stays connected)
sock.send(b"STOP\n")
print(sock.recv(1024).decode())  # "OK"

# Do some processing...
time.sleep(2)

# Resume streaming (no reconnection overhead)
sock.send(b"START\n")

# Read more data...
for i in range(50):
    line = sock.recv(4096).decode()
    data = json.loads(line)
    print(f"Resumed frame {i}")

# Done - disconnect and free camera for other services
sock.send(b"DISCONNECT\n")
sock.close()
```

## Architecture

```
Client              pose_server (8766)       camera_server (8554)
  │                        │                          │
  │──── Connect ──────────>│                          │
  │<─────── OK ────────────│                          │
  │                        │                          │
  │──── START ────────────>│                          │
  │                        │──── Connect ────────────>│
  │                        │<────── OK ───────────────│
  │                        │──── START ───────────────>│
  │                        │<──── H.264 frames ───────│
  │                        │ (decode + pose detect)   │
  │<─── JSON keypoints ────│                          │
  │<─── JSON keypoints ────│<──── H.264 frames ───────│
  │                        │                          │
  │──── STOP ─────────────>│                          │
  │                        │──── STOP ────────────────>│
  │<─────── OK ────────────│  (camera still connected)│
  │                        │                          │
  │──── START ────────────>│  (fast resume)           │
  │                        │──── START ───────────────>│
  │<─── JSON keypoints ────│<──── H.264 frames ───────│
  │                        │                          │
  │─── DISCONNECT ────────>│                          │
  │                        │──── DISCONNECT ──────────>│
  │                        │  (camera now free)       │
```

**Features:**
- Lazy connection: camera connected on first START command
- STOP pauses streaming but keeps camera connection for fast resume
- DISCONNECT releases camera for other services to use
- Minimal resource usage when idle

