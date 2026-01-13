> **[← Back to Main README](../../README.md)**

# Camera Module

Python client and visualization tools for the Raspberry Pi camera streaming server.

## Components

| Component | Description |
|-----------|-------------|
| `client.py` | Thread-safe TCP client for H.264 streaming |
| `ui.py` | Real-time visualization with Dear PyGui |
| `processor.py` | Vision processing framework |
| `processors/` | Vision processing modules (edge detection, etc.) |

## Quick Start

### 1. Install Dependencies

```bash
cd backend
uv sync
```

### 2. Launch the UI

```bash
python -m camera.ui # from the backend dir
```

### 3. Connect to Camera Server

1. Enter the Pi's hostname or IP (e.g., `rpi-hostname.local` or `10.12.194.1`)
2. Click **Connect**
3. Click **Start** to begin streaming

**Note:** Camera uses fixed configuration (640x480 @ 15fps) for reliability and simplicity.

## Camera UI Features

### Main View

- **Raw Camera Feed**: Live camera stream from the Pi
- **Processed Frames**: Up to 3 custom vision processing panes
- **FPS Counter**: Real-time framerate display
- **Status Indicator**: Connection and streaming status

### Controls

| Button | Action |
|--------|--------|
| Connect | Connect to camera server |
| Start | Begin streaming frames |
| Stop | Stop streaming |
| Disconnect | Close connection |
| Refresh Processors | Reload vision processors |


## Vision Processors

Processors allow you to apply real-time computer vision algorithms to the camera stream.

### Included Processors

1. **Canny Edge Detection**: Basic edge detection with fixed thresholds

### Creating Custom Processors

See [processors/README.md](processors/README.md) for detailed documentation.

## Programmatic Usage

### Basic Streaming

```python
from camera import CameraClient

# Create client (buffer_size = number of frames to buffer)
client = CameraClient(buffer_size=30)

# Connect to camera server
client.connect("rpi-hostname.local", 8554)

# Start streaming (camera uses fixed 640x480 @ 15fps)
client.start()

# Get frames (returns NumPy array in BGR format)
while True:
    frame = client.get_frame(timeout=1.0)
    if frame is not None:
        print(f"Frame: {frame.shape}")  # (480, 640, 3) in BGR
        # Process frame with OpenCV, ML models, etc...

# Cleanup
client.stop()
client.disconnect()
```

### With Callbacks

```python
def process_frame(frame):
    """Called automatically for each frame."""
    print(f"Received frame: {frame.shape}")

client = CameraClient()
client.connect("rpi-hostname.local", 8554)
client.register_callback(process_frame)
client.start()

# Frames are now processed in background
time.sleep(10)

client.stop()
client.disconnect()
```

### With OpenCV Display

```python
import cv2
from camera import CameraClient

client = CameraClient()
client.connect("rpi-hostname.local", 8554)
client.start()

print("Press 'q' to quit")
while True:
    frame = client.get_frame(timeout=0.1)
    if frame is not None:
        cv2.imshow('Camera', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

cv2.destroyAllWindows()
client.stop()
client.disconnect()
```

### Vision Processing

```python
from camera import CameraClient
from camera.processor import discover_processors, get_processors

# Load processors
discover_processors()
processors = get_processors()

client = CameraClient()
client.connect("rpi-hostname.local", 8554)
client.start()

while True:
    frame = client.get_frame(timeout=1.0)
    if frame is not None:
        # Apply all processors
        for proc in processors:
            processed = proc.process(frame)
            if processed is not None:
                # Display or save processed frame
                print(f"{proc.name}: {processed.shape}")
                # Or display with OpenCV:
                # cv2.imshow(proc.name, processed)

client.stop()
client.disconnect()
```

## Client API Reference

### CameraClient

```python
class CameraClient(buffer_size: int = 30)
```

Thread-safe TCP client for camera streaming.

#### Methods

**`connect(ip: str, port: int = 8554, timeout: float = 5.0) -> bool`**
- Connect to camera server
- Returns True if successful

**`disconnect() -> bool`**
- Disconnect from server
- Stops streaming if active

**`config(fps: int = None, width: int = None, height: int = None, gop: int = None) -> bool`**
- **DEPRECATED** - Camera uses fixed configuration (640x480 @ 15fps)
- Kept for backwards compatibility but does nothing
- Always returns True

**`start() -> bool`**
- Begin streaming frames
- Starts background receiver thread

**`stop() -> bool`**
- Stop streaming frames

**`get_frame(timeout: float = None) -> Optional[np.ndarray]`**
- Get next frame from queue
- timeout=None: non-blocking
- Returns numpy array (H, W, 3) in BGR or None

**`register_callback(callback: Callable[[np.ndarray], None])`**
- Register function to be called for each frame
- Called from background thread

**`clear_callbacks()`**
- Remove all registered callbacks

**`is_connected() -> bool`**
- Check if connected to server

**`is_streaming() -> bool`**
- Check if streaming is active

**`get_queue_size() -> int`**
- Get number of frames in queue

**`get_resolution() -> Tuple[int, int]`**
- Get configured resolution (width, height)

**`get_fps() -> int`**
- Get configured FPS


## Architecture

### Server Design (Always-Running Camera)

```
Server Start → rpicam-vid starts (640x480 @ 15fps)
                      ↓
            Camera runs continuously
                      ↓
        ┌─────────────┴─────────────┐
        │                           │
   No Client                   Client Connected
        │                           │
  Frames discarded              START command
        │                           │
        └──────────────┬────────────┘
                      ↓
                 H.264 Stream
                      ↓
              Python Client (PyAV)
                      ↓
              NumPy Frames (BGR)
```

**Key Design Points:**
- Camera starts once at server initialization
- Runs continuously until server shutdown
- Frames discarded when no client is streaming
- START/STOP commands control frame forwarding, not camera
- More reliable than start/stop approach

### Data Flow

```
Pi Camera → rpicam-vid → H.264 → TCP (8554) → Python Client → PyAV → NumPy
                (Always Running)     (On START)              (Decoder)  (BGR)
```

## Troubleshooting

### UI won't start

```bash
# Check dependencies
pip list | grep -E 'dearpygui|opencv|numpy|av'

# Install missing
pip install dearpygui opencv-python numpy av
```

### No frames received

- Check camera server is running on Pi
- Verify network connectivity: `ping rpi-hostname.local`
- Try with IP address instead of hostname
- Check firewall isn't blocking port 8554

### Low FPS / Choppy video

- Close other applications on PC
- Check network bandwidth (camera uses ~1-2 Mbps)
- Disable heavy vision processors
- Reduce buffer size to lower latency

### Processor not loading

- Check file is in `backend/camera/processors/` directory
- Ensure `@register_processor` decorator is used
- Use absolute imports: `from camera.processor import register_processor`
- Click **Refresh Processors** button
- Check terminal for error messages

### "Buffer full" or memory issues

- Reduce buffer size: `CameraClient(buffer_size=10)`
- Call `get_frame()` more frequently
- Simplify vision processors
- Check processor performance (should be < 70ms per frame for 15fps)