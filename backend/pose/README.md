> **[← Back to Main README](../../README.md)**

# Pose Client

Client library for connecting to the pose server and receiving real-time pose estimation data.

## Overview

The pose client connects to the pose server (running on Raspberry Pi) and receives MoveNet pose keypoints over TCP. It provides a thread-safe interface with queue-based buffering and callback support.

## Files

- **`client.py`** - Thread-safe TCP client for pose data streaming
- **`ui.py`** - Simple OpenCV visualization of pose keypoints and skeleton
- **`test_connection.py`** - Connection test script

## Quick Start

### Test Connection

```bash
cd backend/pose
python test_connection.py 10.12.194.1
```

This will connect to the pose server, receive data for 5 seconds, and print statistics.

### Visualization UI

```bash
cd backend/pose
python ui.py 10.12.194.1
```

**Controls:**
- `q` - Quit
- `l` - Toggle keypoint labels

**Options:**
```bash
python ui.py <ip> --port 8766 --width 640 --height 480 --show-labels --no-fps
```

## Usage

### Basic Example

```python
from pose.client import PoseClient
import time

# Create client
client = PoseClient()

# Connect to server
if client.connect("10.12.194.1", port=8766):
    # Start streaming
    client.start()
    
    # Get pose data
    for i in range(100):
        data = client.get_data(timeout=0.1)
        if data:
            keypoints = data['kp']  # List of detected keypoints
            timestamp = data['ts']  # Timestamp in milliseconds
            
            print(f"Frame {i}: {len(keypoints)} keypoints")
            for kp in keypoints:
                idx = kp['i']    # Keypoint index (0-16)
                x = kp['x']      # Normalized x coordinate (0-1)
                y = kp['y']      # Normalized y coordinate (0-1)
                conf = kp['c']   # Confidence score (0-1)
    
    # Stop and disconnect
    client.stop()
    client.disconnect()
```

### With Callbacks

```python
from pose.client import PoseClient

def on_pose_data(data):
    keypoints = data['kp']
    print(f"Received {len(keypoints)} keypoints")

client = PoseClient()
client.connect("10.12.194.1")
client.register_callback(on_pose_data)
client.start()

# Callbacks are called automatically in background thread
time.sleep(10)

client.stop()
client.disconnect()
```

## Data Format

The pose server sends JSON lines with the following format:

```json
{
  "ts": 1703721234567,
  "kp": [
    {"i": 0, "x": 0.512, "y": 0.234, "c": 0.95},
    {"i": 5, "x": 0.423, "y": 0.456, "c": 0.87}
  ]
}
```

**Fields:**
- `ts` - Timestamp in milliseconds
- `kp` - Array of detected keypoints (only those above confidence threshold)
  - `i` - Keypoint index (0-16)
  - `x` - Normalized x coordinate (0-1, left to right)
  - `y` - Normalized y coordinate (0-1, top to bottom)
  - `c` - Confidence score (0-1)

## Keypoint Indices

MoveNet detects 17 keypoints:

```
0:  nose          5:  left_shoulder   11: left_hip
1:  left_eye      6:  right_shoulder  12: right_hip
2:  right_eye     7:  left_elbow      13: left_knee
3:  left_ear      8:  right_elbow     14: right_knee
4:  right_ear     9:  left_wrist      15: left_ankle
                  10: right_wrist     16: right_ankle
```

## API Reference

### PoseClient

#### Methods

- **`connect(ip, port=8766, timeout=5.0)`** - Connect to pose server
- **`disconnect()`** - Disconnect from server
- **`start()`** - Start streaming pose data
- **`stop()`** - Stop streaming (keeps connection)
- **`get_data(timeout=None)`** - Get next pose sample from queue
- **`register_callback(callback)`** - Register callback for new data
- **`clear_callbacks()`** - Remove all callbacks
- **`is_connected()`** - Check connection status
- **`is_streaming()`** - Check streaming status
- **`get_queue_size()`** - Get number of samples in queue

#### Constructor

```python
PoseClient(buffer_size=100)
```

**Args:**
- `buffer_size` - Maximum samples to buffer (default: 100)

## Integration with Other Modules

The pose client follows the same pattern as the camera and IMU clients:

```python
from camera.client import CameraClient
from imu.client import IMUClient
from pose.client import PoseClient

# All three use the same interface
camera = CameraClient()
imu = IMUClient()
pose = PoseClient()

# Connect to all sensors
camera.connect("10.12.194.1", 8554)
imu.connect("10.12.194.1", 8765)
pose.connect("10.12.194.1", 8766)

# Start all streams
camera.start()
imu.start()
pose.start()

# Get synchronized data
frame = camera.get_frame()
imu_data = imu.get_data()
pose_data = pose.get_data()
```

## Troubleshooting

**Connection refused:**
- Check if pose_server is running: `systemctl status pose_server`
- Verify IP address and port
- Test network: `ping <ip>`

**No data received:**
- Pose server needs camera_server to be running
- Check camera_server status: `systemctl status camera_server`
- Verify camera is working: `rpicam-hello`

**Low frame rate:**
- Pose estimation is CPU-intensive (~50% on Pi Zero 2W)
- Frame rate depends on camera server (15 FPS max)
- Check server logs for errors

## See Also

- [Pose Server README](../../sensing/picam3/pose/README.md) - Server-side documentation
- [Camera Client](../camera/README.md) - Camera streaming client
- [IMU Client](../imu/README.md) - IMU data client

