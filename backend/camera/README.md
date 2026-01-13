> **[← Back to Main README](../../README.md)** | **[← Back to Backend Guide](../README.md)**

# Camera Client API

Python client for the H.264 streaming camera server.

## Overview
*   **Efficiency**: Video is H.264 encoded on the Pi and decoded on the client.
*   **Fixed Config**: 640x480 @ 15fps (optimized for WiFi reliability).
*   **Thread-safe**: Background thread handles buffering and decoding.

## Programmatic Usage

### Basic Example (OpenCV)

```python
import cv2
from camera import CameraClient

client = CameraClient(buffer_size=10)
client.connect("10.12.194.1")
client.start()

print("Streaming... Press 'q' to quit.")
try:
    while True:
        # Get latest frame (non-blocking)
        frame = client.get_frame(timeout=1.0)
        
        if frame is not None:
            cv2.imshow('Camera', frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
finally:
    client.stop()
    client.disconnect()
    cv2.destroyAllWindows()
```

### Callbacks (Event Driven)

```python
def on_frame(frame):
    print(f"Frame received: {frame.shape}")

client = CameraClient()
client.connect("10.12.194.1")
client.register_callback(on_frame)
client.start()
```

## API Reference

### `CameraClient(buffer_size=30)`

*   **`connect(ip, port=8554)`**: Connect to server.
*   **`start()`**: Start receiving frames.
*   **`stop()`**: Stop receiving.
*   **`get_frame(timeout=None)`**: Return latest frame as BGR NumPy array `(480, 640, 3)`. Returns `None` if queue empty.
*   **`register_callback(func)`**: Register function called on every frame.

## Troubleshooting
See **[DEBUGGING.md](../../../DEBUGGING.md)** for server connection issues.