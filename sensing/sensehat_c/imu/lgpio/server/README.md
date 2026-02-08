> **[← Back to Main README](../../../../../README.md)**

# IMU TCP Server

A minimal, high-performance TCP server for streaming IMU data from the SenseHat C sensors.

## Features

- Single-client TCP server
- Command-based API (START, STOP, DISCONNECT)
- JSON text output format
- Optimized for maximum data rates with:
  - `TCP_NODELAY` for low latency
  - Pre-formatted JSON strings (no library overhead)
  - No dynamic memory allocation in streaming loop

## Building

From the `lgpio/` directory:

```bash
# Build only the server
make imu_server

# Or build both the example and server
make all
```

## Running

### Manual Execution

```bash
# Default port (8765)
sudo ./imu_server

# Custom port
sudo ./imu_server 9000
```

**Note:** `sudo` is required for I2C access via lgpio.

### As a System Service

To run the server automatically on boot, install it as a systemd service:

```bash
# Copy the service file
sudo cp imu_server.service /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable and start the service
sudo systemctl enable imu_server.service
sudo systemctl start imu_server.service

# Check status
sudo systemctl status imu_server.service

# View logs
sudo journalctl -u imu_server.service -f
```

See the main [README.md](../../README.md) for more details on systemd service management.

## API Protocol

### Connection
When a client connects, the server responds with:
```
OK
```

### Commands

| Command | Description | Response |
|---------|-------------|----------|
| `START\n` | Initialize IMU and begin streaming data | JSON lines (see below) |
| `STOP\n` | Stop streaming | `OK\n` |
| `DISCONNECT\n` | Close connection | Connection closes |

### Data Format

Each line is a JSON object with the following fields:

```json
{"ts":123456,"r":1.23,"p":3.45,"y":5.67,"ax":100,"ay":200,"az":300,"gx":10,"gy":20,"gz":30,"mx":1,"my":2,"mz":3,"t":25.5}
```

Fields:
- `ts` - Timestamp in milliseconds (monotonic clock)
- `r` - Roll angle (degrees)
- `p` - Pitch angle (degrees)  
- `y` - Yaw angle (degrees)
- `ax`, `ay`, `az` - Accelerometer raw values (X, Y, Z)
- `gx`, `gy`, `gz` - Gyroscope raw values (X, Y, Z)
- `mx`, `my`, `mz` - Magnetometer raw values (X, Y, Z)
- `t` - Temperature (°C)

## Client Example (Python)

For a robust thread-safe client and visualization UI, see the **[Backend README](../../../../../backend/README.md)**.

Minimal example:

```python
import socket
import json

# Connect to server
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect(('localhost', 8765))
response = sock.recv(1024).decode()
print(f"Connected: {response}")

# Start streaming
sock.send(b"START\n")

# Read 100 samples
for i in range(100):
    line = sock.recv(512).decode()
    data = json.loads(line)
    print(f"Roll: {data['r']:.2f}, Pitch: {data['p']:.2f}, Yaw: {data['y']:.2f}")

# Stop streaming
sock.send(b"STOP\n")
response = sock.recv(1024).decode()
print(f"Stopped: {response}")

# Disconnect
sock.send(b"DISCONNECT\n")
sock.close()
```

## Example Client (netcat)

```bash
# Connect and interact manually
nc localhost 8765
OK
START
{"ts":123456,...}
{"ts":123457,...}
...
STOP
OK
DISCONNECT
```

## Performance

The server can achieve high data rates (500-1000 Hz) depending on:
- IMU sensor ODR (Output Data Rate) configuration
- Network conditions
- Client processing speed

The default QMI8658 configuration in the library uses:
- Accelerometer: 1000Hz
- Gyroscope: 500Hz

## Troubleshooting

**Permission denied on I2C:**
```bash
sudo ./imu_server
```

**Port already in use:**
```bash
# Use a different port
sudo ./imu_server 9000
```

**IMU initialization fails:**
- Check I2C is enabled: `ls /dev/i2c-*`
- Verify sensor connections
- Check `dmesg` for I2C errors

