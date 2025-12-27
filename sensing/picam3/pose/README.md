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
python3 camera_demo.py --ip localhost --port 8554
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

```bash
cd movenet/
python3 pose_server.py --port 8766
```

**Protocol:**
- Connect to port 8766
- Receive "OK\n" welcome message
- Send "START\n" to begin streaming pose data
- Receive JSON lines with pose keypoints
- Send "STOP\n" to pause streaming
- Send "DISCONNECT\n" to close connection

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

## Performance Tips

- **Camera Server:** Runs at 640x480 @ 15fps (optimized for pose estimation)
- **Pose Server:** ~10Hz keypoint updates (adjustable with sleep in code)
- **CPU Load:** ~40-60% on Pi Zero 2W with both servers running
- **Threshold:** Increase to 0.4-0.5 to reduce false positives and CPU load

## Client Example

```python
import socket
import json

# Connect to pose server
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect(("raspberrypi.local", 8766))
print(sock.recv(1024).decode())  # "OK"

# Start streaming
sock.send(b"START\n")

# Read pose data
while True:
    line = sock.recv(4096).decode()
    data = json.loads(line)
    print(f"Detected {len(data['kp'])} keypoints")
    for kp in data['kp']:
        print(f"  Keypoint {kp['i']}: ({kp['x']:.3f}, {kp['y']:.3f}) conf={kp['c']:.2f}")
```

## Architecture

```
┌─────────────────┐      H.264       ┌──────────────┐
│ camera_server   │ ──────────────> │ pose_server  │
│ (port 8554)     │   localhost      │ (port 8766)  │
└─────────────────┘                  └──────────────┘
                                            │
                                            │ JSON/TCP
                                            ▼
                                     ┌──────────────┐
                                     │ Your Client  │
                                     └──────────────┘
```

The pose server connects to the camera server locally, processes frames with MoveNet, and serves pose data to network clients.

