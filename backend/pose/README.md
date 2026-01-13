> **[← Back to Main README](../../README.md)** | **[← Back to Backend Guide](../README.md)**

# Pose Client API

Client for receiving real-time MoveNet pose keypoints.

## Data Format (JSON)

Each pose object contains:
*   **`kp`**: List of 17 keypoints.
*   **`ts`**: Timestamp (ms).

**Keypoint Fields:**
*   `i` (Index 0-16)
*   `x`, `y` (Normalized 0-1)
*   `c` (Confidence 0-1)

**Keypoint Map:**
```
0:nose  1:L-eye  2:R-eye  3:L-ear  4:R-ear
5:L-sho 6:R-sho  7:L-elb  8:R-elb  9:L-wri 10:R-wri
11:L-hip 12:R-hip 13:L-kne 14:R-kne 15:L-ank 16:R-ank
```

## Usage

### Basic Trace
```python
from pose.client import PoseClient

client = PoseClient()
client.connect("10.12.194.1")
client.start()

# Read 100 frames
for _ in range(100):
    data = client.get_data(timeout=1.0)
    if data:
        # Access nose (index 0)
        nose = next(k for k in data['kp'] if k['i'] == 0)
        print(f"Nose: ({nose['x']:.2f}, {nose['y']:.2f})")

client.stop()
client.disconnect()
```

## API Reference

### `PoseClient(buffer_size=100)`

*   **`connect(ip, port=8766)`**: Connect to server.
*   **`start()` / `stop()`**: Control streaming.
*   **`get_data(timeout=None)`**: Get next JSON pose object.
*   **`register_callback(func)`**: Register background callback.

## Troubleshooting
*   **No Data**: Pose server depends on Camera server. Ensure `camera_server` is running on the Pi.
