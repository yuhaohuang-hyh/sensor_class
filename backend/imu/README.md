> **[← Back to Main README](../../README.md)**

# IMU Client

Client library for connecting to the IMU server and receiving real-time sensor data (Accelerometer, Gyroscope, Magnetometer).

## Overview

The IMU client connects to the high-performance C++ IMU server running on the Raspberry Pi. It receives JSON-formatted sensor readings over TCP and provides a thread-safe interface for Python applications.

## Files

- **`client.py`** - Thread-safe TCP client for IMU streaming
- **`ui.py`** - Real-time plotting dashboard using Dear PyGui
- **`ui_simple.py`** - Minimalistic console/matplotlib visualizer (optional)
- **`processors/`** - Directory for custom signal processing modules

## Quick Start

### Visualization UI

The easiest way to test the IMU is to run the provided dashboard:

```bash
cd backend
python -m imu.ui
```

**Controls:**
- **Connect**: Connect to the Pi (defaults to `10.12.194.1`)
- **Start/Stop**: Control data streaming
- **Processors**: Select custom filters to apply to the data

## Usage

### Basic Example

```python
from imu.client import IMUClient
import time

# Create client
client = IMUClient()

# Connect to server
if client.connect("10.12.194.1", port=8765):
    # Start streaming
    client.start()
    
    # Get 100 samples
    for i in range(100):
        # Timeout ensures we don't block forever if connection lost
        data = client.get_data(timeout=1.0)
        
        if data:
            # Print Orientation (Roll, Pitch, Yaw)
            print(f"R: {data['r']:.2f}, P: {data['p']:.2f}, Y: {data['y']:.2f}")
            
            # Print Acceleration
            print(f"Accel: X={data['ax']:.2f}, Y={data['ay']:.2f}, Z={data['az']:.2f}")
            
    # Cleanup
    client.stop()
    client.disconnect()
```

### With Callbacks

Useful for event-driven applications or background processing.

```python
from imu.client import IMUClient
import time

def on_imu_data(data):
    """Called automatically when new data arrives"""
    # Detect shake (simple example)
    accel_mag = (data['ax']**2 + data['ay']**2 + data['az']**2)**0.5
    if accel_mag > 2.0:
        print("SHAKE DETECTED!")

client = IMUClient()
client.connect("10.12.194.1")
client.register_callback(on_imu_data)
client.start()

# Main thread is free to do other things
time.sleep(10)

client.stop()
client.disconnect()
```

## Data Format

The IMU server sends JSON objects with the following keys:

| Key | Description | Unit |
|-----|-------------|------|
| `r` | Roll | Degrees |
| `p` | Pitch | Degrees |
| `y` | Yaw | Degrees |
| `ax` | Accelerometer X | g (9.8 m/s²) |
| `ay` | Accelerometer Y | g |
| `az` | Accelerometer Z | g |
| `gx` | Gyroscope X | deg/s |
| `gy` | Gyroscope Y | deg/s |
| `gz` | Gyroscope Z | deg/s |
| `mx` | Magnetometer X | uT |
| `my` | Magnetometer Y | uT |
| `mz` | Magnetometer Z | uT |
| `t` | Temperature | Celsius |

## API Reference

### IMUClient

```python
class IMUClient(buffer_size: int = 1000)
```

#### Methods

- **`connect(ip: str, port: int = 8765, timeout: float = 5.0) -> bool`**
    - Connect to the IMU server. Returns `True` on success.
- **`disconnect() -> bool`**
    - Disconnect from the server.
- **`start() -> bool`**
    - Send `START` command to begin data streaming.
- **`stop() -> bool`**
    - Send `STOP` command to pause data streaming.
- **`get_data(timeout: float = None) -> dict`**
    - Get the next data sample from the queue. Returns `None` if empty/timeout.
- **`register_callback(callback: callable)`**
    - Register a function `f(data)` to be called on every new sample.
- **`is_connected() -> bool`**
    - Check connection status.

## Troubleshooting

- **Connection Refused**: Ensure `imu_server` service is running on the Pi (`sudo systemctl status imu_server`).
- **No Data**: Ensure you called `client.start()`.
- **Lag/Drift**: The server streams at high frequency (>50Hz). If your processing is slow, the queue might fill up. Use a smaller `buffer_size` if you only need the latest data.
