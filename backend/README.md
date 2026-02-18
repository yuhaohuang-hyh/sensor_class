> **[← Back to Main README](../README.md)**

# Backend - Client Tools & Visualization

This directory contains the Python client applications that run on your computer (Mac/Windows/Linux) to interact with the Raspberry Pi sensing kit.

## Quick Setup (Mac/Linux)

1. Install uv using curl
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```
2.  **Install Dependencies**:
```bash
cd backend
uv venv --python 3.10.17
uv sync
source .venv/bin/activate
```
3.  **Verify Connection**: Ensure you can `ping 10.12.194.1`.

## Quick Setup (Windows)

1. Install VSCode. 
2. Open VSCode and open a terminal (use the command prompt instead of power shell for terminal)
3. Install UV using winget

```cmd
winget install --id=astral-sh.uv  -e
```
4. Clone the repo and go to backend/ folder in repo.
5. Create and activate virtual env.
```cmd
uv venv --python 3.10.17
.venv\Scripts\activate
uv sync
```

3.  **Verify Connection**: Ensure you can `ping 10.12.194.1`.

---

## Universal UI Guide

All client tools (`imu.ui`, `camera.ui`, `pose.ui`, `whisplay.ui`) share a similar interface.

### Running a Tool
Execute the module from the `backend` directory:

```bash
python -m <module>.ui
# Example: python -m camera.ui
```

### Controls
*   **Connect**: Enter the Pi's IP (default `10.12.194.1`) and click Connect.
*   **Start**: Begin data streaming.
*   **Stop**: Pause data streaming.
*   **Disconnect**: Close the connection.
*   **Refresh Processors**: Reload custom processor files (for IMU/Camera).

### Specific Modules

| Module | Command | Features | API Docs |
|--------|---------|----------|----------|
| **IMU** | `python -m imu.ui` | Plot Accel/Gyro/Mag/Orientation. | [Client API](imu/README.md) / [Processors](imu/processors/README.md) |
| **Camera** | `python -m camera.ui` | H.264 Video Streaming (640x480 @ 15fps). | [Client API](camera/README.md) / [Processors](camera/processors/README.md) |
| **Pose** | `python -m pose.ui` | Overlay 17-keypoint skeleton on video. | [Client API](pose/README.md) |
| **Whisplay**| `python -m whisplay.ui`| Control Screen, LEDs, and TTS. | [Client API](whisplay/README.md) |

---

## Student Development (Processors)

Write custom algorithms without touching the UI code.

*   **IMU Processors** (`backend/imu/processors/`): Create filters for sensor data.
*   **Camera Processors** (`backend/camera/processors/`): Create computer vision algorithms.

**How to add a processor:**
1.  Create a file (e.g., `my_process.py`) in the respective `processors/` folder.
2.  Use the `@register_processor` decorator.
3.  Click **Refresh Processors** in the UI.

---

## Troubleshooting

*   **"Connection Refused"**: Check server status on Pi (see [DEBUGGING.md](../DEBUGGING.md)).
*   **Empty Plots/Black Screen**: Click "Start". Check firewall.
*   **Processor Missing**: Check console for syntax errors in your python file.