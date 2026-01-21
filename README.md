# RPI-Zero Sensing Kit Guide

![Status](https://img.shields.io/badge/Status-Active-success)

Welcome to the **RPI-Zero Sensing Kit**! 

This guide is designed for users who have received a **pre-assembled kit** or a **pre-configured SD card**. 
If you are building the image from scratch, please switch to the **[Clean Install Guide](clean_install.md)**.

---

## 1. Getting Started

Your kit includes a Raspberry Pi Zero 2W with a pre-flashed SD card containing all necessary drivers and servers for:
*   IMU (Accelerometer, Gyroscope, Magnetometer)
*   Camera (H.264 Streaming)
*   Pose Estimation
*   Audio & Display (WhisPlay HAT)

**Do NOT wipe the SD card** unless instructed.

## 2. Connect via USB (RNDIS)

This method allows you to connect to the Pi using a single USB cable, without needing WiFi.

1.  Connect the micro-USB cable to the **USB port** (the one closer to the center, NOT the PWR port).
2.  Connect the other end to your computer.
3.  Wait ~60 seconds for the device to boot (Green LED should be solid or flickering).
4.  Your computer should detect a new network interface (`Raspberry Pi USB Gadget` on Mac, `enp<x>` on Linux, `Remote NDIS Network Device` on Windows).

**[For detailed instructions on Linux/Windows, see DEBUGGING.md.](DEBUGGING.md)**

### SSH Connection
Open your terminal (PowerShell on Windows) and run:

```bash
ssh pi@10.12.194.1
# Password: abc029
```

> **Having trouble?**
> *   Windows users often need to install a driver.
> *   Mac users might need to check Network settings.
> *   Linux users might need to assign IP manually.
> *   **See [DEBUGGING.md](DEBUGGING.md) for detailed troubleshooting steps.**

## 3. Connect to WiFi

The kit is configured to broadcast a configuration hotspot if it cannot connect to a known network.

1.  Power on the Pi.
2.  On your phone or laptop, look for a WiFi network named **`RPI-Zero (<MAC_ADDRESS>)`**.
3.  Connect to it. A captive portal should open (or visit `http://192.168.42.1`).
4.  Select your local WiFi network and enter the password.
5.  The Pi will reset network settings and join your WiFi. If it fails to connect, it will revert to the configuration hotspot.

Once connected to WiFi, you can SSH using the hostname:
```bash
ssh pi@rpi-<MAC_ADDRESS>.local
```
*(Replace `<MAC_ADDRESS>` with the actual address found in the hotspot name, e.g., `rpi-d83add56b21a.local`)*

## 4. Using the Device

The Raspberry Pi runs **servers** that stream data. You run **clients** on your laptop to visualize this data.

### [Step-by-Step Client Guide (Backend)](backend/README.md)

Go to the **[Backend README](backend/README.md)** to set up the Python clients on your computer. This includes:
*   **IMU Real-time Plotting**: Visualize sensor data.
*   **Camera Streaming**: View live video.
*   **Pose Estimation**: See body tracking.
*   **Audio/Display Control**: Send text/images to the HAT.

## 5. Advanced Verification

If you are an advanced user or debugging, you can check the servers on the Pi directly:

**Server Status:**
```bash
sudo systemctl status imu_server camera_server pose_server audio_server display_server
```

**Manual Logs:**
```bash
journalctl -u imu_server -f
```

## Documentation Index

*   **[Clean Install Guide](clean_install.md)**: Build the system from scratch.
*   **[Debugging Guide](DEBUGGING.md)**: Troubleshoot connection/hardware issues.
*   **Backend (Client) Tools**:
    *   [Main Client README](backend/README.md)
    *   [IMU Processors](backend/imu/processors/README.md)
    *   [Camera Processors](backend/camera/processors/README.md)
*   **Server Details (Sensing)**:
    *   [IMU Server](sensing/sensehat_c/imu/lgpio/server/README.md)
    *   [Camera Server](sensing/picam3/server/README.md)
    *   [Pose Server](sensing/picam3/pose/README.md)
    *   [Audio/Display Server](sensing/Whisplay/server/README.md)
