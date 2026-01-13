> **[← Back to Main README](../README.md)**

# Backend - IMU Data Visualization Client

Python-based client application for streaming and visualizing IMU data from the Raspberry Pi server in real-time.

## Features

- **Real-time visualization** with Dear PyGui (GPU-accelerated plotting)
- **Thread-safe TCP client** for reliable data streaming
- **Modular signal processing** framework
- **Student-friendly** - easy to extend with custom processors
- **Multiple signal views** - Raw and processed data side-by-side

## Setup

### Prerequisites

- Python 3.8 or higher
- [uv](https://docs.astral.sh/uv/) package manager

### Installation

```bash
# Navigate to backend directory
cd backend

# Create virtual environment with uv
uv venv

# Activate virtual environment
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
uv sync
```

## Quick Start

### 1. Test Connection to IMU Server

First, make sure your Raspberry Pi IMU server is running (see `sensing/sensehat_c/README.md`).

Then test the connection:

```bash
# From backend directory with venv activated
python -m imu.test_connection 10.12.194.1

# Or specify port and number of samples
python -m imu.test_connection 10.12.194.1 8765 20
```

You should see sample data printed to the console.

### 2. Launch the UI Application

```bash
python -m imu.ui
```

This will open the Dear PyGui visualization window.

### 3. Connect and Stream

1. Enter your Raspberry Pi's IP address (e.g., `192.168.1.100`)
2. Click **Connect**
3. Click **Start** to begin streaming
4. View real-time IMU data in the plots
5. Click **Stop** to pause streaming
6. Click **Disconnect** when done

## Directory Structure

```
backend/
├── pyproject.toml          # uv project configuration
├── README.md              # This file
└── imu/                   # IMU client module
    ├── __init__.py
    ├── client.py          # Thread-safe TCP client
    ├── test_connection.py # Connection test script
    ├── ui.py              # Dear PyGui visualization
    ├── processor.py       # Signal processing framework
    └── processors/        # Student assignment folder
        ├── __init__.py
        ├── example_smooth.py  # Example processor
        └── README.md          # Student instructions
```

## UI Components

### Control Bar
- **IP/Port inputs**: Server connection details
- **Connect/Disconnect**: Manage server connection
- **Start/Stop**: Control data streaming
- **Status indicator**: Connection/streaming status

### Raw Signals Pane
Four real-time plots showing:
- **Accelerometer**: X, Y, Z axes in m/s² (auto-scaled, converted from raw values)
- **Gyroscope**: X, Y, Z axes (raw values, auto-scaled)
- **Rotation**: Roll, Pitch, Yaw angles in degrees (auto-scaled)
- **Magnetometer**: X, Y, Z axes (raw values, auto-scaled)

Toggle buttons to show/hide entire plot panes for each sensor type.

### Processed Signals Panes
Three panes for student-created signal processors:
- Loads from `imu/processors/` folder
- Click **"Refresh Processors"** button to reload after creating/editing processors
- Each processor gets its own visualization pane
- No restart needed - just refresh!
- See `imu/processors/README.md` for assignment details

## Creating Custom Processors

Students can create custom signal processing functions by adding Python files to `imu/processors/`:

```python
# imu/processors/my_filter.py
from ..processor import register_processor

@register_processor("My Filter", "Description of what it does")
def my_filter(data, history):
    """Process IMU data."""
    processed = data.copy()
    
    # Your processing code here
    # Example: smooth accelerometer X-axis
    if len(history) > 10:
        recent = history[-10:]
        processed['ax'] = sum(s['ax'] for s in recent) / len(recent)
    
    return processed
```

Click the **"Refresh Processors"** button in the UI, and your processor will appear!

See `imu/processors/README.md` for detailed instructions and assignment ideas.

## Data Format

Each IMU sample is a dictionary:

```python
{
    'ts': 1234567,      # Timestamp (ms)
    'r': 1.23,          # Roll angle (degrees)
    'p': 4.56,          # Pitch angle (degrees)
    'y': 7.89,          # Yaw angle (degrees)
    'ax': 100,          # Accel X (raw, ~1000 = 1g)
    'ay': 200,          # Accel Y (raw, ~1000 = 1g)
    'az': 300,          # Accel Z (raw, ~1000 = 1g)
    'gx': 10,           # Gyro X (raw)
    'gy': 20,           # Gyro Y (raw)
    'gz': 30,           # Gyro Z (raw)
    'mx': 1,            # Mag X (raw)
    'my': 2,            # Mag Y (raw)
    'mz': 3,            # Mag Z (raw)
    't': 25.5           # Temperature (°C)
}
```

**Note**: In the UI, accelerometer values are automatically converted to m/s² by multiplying raw values by 0.00981 (9.81/1000).

## Programmatic Usage

You can also use the client programmatically:

```python
from imu.client import IMUClient

# Create client
client = IMUClient()

# Connect to server
if client.connect("192.168.1.100"):
    print("Connected!")
    
    # Start streaming
    client.start()
    
    # Read data
    for i in range(100):
        data = client.get_data(timeout=1.0)
        if data:
            print(f"Roll: {data['r']:.2f}°")
    
    # Stop and disconnect
    client.stop()
    client.disconnect()
```

## Troubleshooting

### Connection Issues

**Problem**: Can't connect to server

**Solutions**:
- Verify Raspberry Pi IP address (try `ping <ip>`)
- Check server is running: `sudo systemctl status imu_server`
- Check firewall settings on Raspberry Pi
- Ensure both devices are on same network

### No Data Appearing

**Problem**: Connected but no plots updating

**Solutions**:
- Click the **Start** button after connecting
- Check terminal for error messages
- Verify server is actually streaming: `nc <ip> 8765` then type `START`

### Processor Not Loading

**Problem**: Created processor but doesn't appear in UI

**Solutions**:
- Click the **"Refresh Processors"** button in the UI
- Check filename ends with `.py` and doesn't start with `_`
- Verify `@register_processor` decorator is used
- Look for Python syntax errors in terminal output
- Check that processor file is in `backend/imu/processors/` directory

### UI Performance Issues

**Problem**: UI is slow or choppy

**Solutions**:
- Reduce buffer size in `ui.py` (default 500 samples)
- Disable some raw signal plots with toggle buttons
- Close other applications
- Check CPU usage during streaming


### Code Formatting

```bash
# Format code with black
black imu/

# Lint with ruff
ruff check imu/
```

## For Students

See the detailed assignment instructions in:
- `imu/processors/README.md` - Signal processing assignment
- `imu/processors/example_smooth.py` - Working example

## License

Part of the RPI Zero Setup project.

