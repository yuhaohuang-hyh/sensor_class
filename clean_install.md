# Clean Installation Guide (Builder's Guide)

This guide is for those who want to build the Raspberry Pi Zero 2W image from scratch, starting with a native Raspberry Pi OS installation.

## Step 1: Download Raspberry Pi Imager
- Download Raspberry Pi Imager from [Raspberry Pi website](https://www.raspberrypi.com/software/)
- Install and Open Raspberry Pi Imager

## Step 2: Flash SD Card

1.  **Device**: Select `RASPBERRY Pi ZERO 2 W`.
2.  **OS**: Select `Raspberry Pi OS (64-bit)`.
3.  **Storage**: Select your SD card.
4.  **Customization** (Click 'Edit Settings'):
    *   **Hostname**: `pi`
    *   **Username**: `pi`
    *   **Password**: `abc029` (or your preferred password)
    *   **WiFi**: Configure your local WiFi if desired (or use `CMU-DEVICE` / Open Network).
    *   **SSH**: Enable SSH (Use password authentication).
5.  **Write**: Flashing will erase existing data.

## Step 3: Enable USB Gadget Mode

**Note:** This step is crucial for connecting via USB without WiFi.
You may need to access the Pi via a monitor/keyboard first, or mount the SD card and edit files manually.

```bash
sudo apt update
sudo apt install rpi-usb-gadget
sudo rpi-usb-gadget on
sudo reboot
```

## Step 4: First Connection (USB)

1.  Connect the Pi Zero to your computer using the **USB** port (not PWR).
2.  Wait for the device to boot (Green LED solid/flickering).
3.  Your computer should detect a new network interface (`RNDIS/Ethernet Gadget`).
4.  Standard IP is usually `10.12.194.1` (Pi side) and you get an IP via DHCP.
5.  SSH into the Pi:
    ```bash
    ssh pi@10.12.194.1
    # or
    ssh pi@raspberrypi.local
    ```

> **Troubleshooting:**
> If you cannot connect or the device doesn't show up, please refer to **[DEBUGGING.md](DEBUGGING.md)** for detailed Windows/macOS/Linux driver setup steps.

## Step 5: Clone Development Repository

All subsequent steps require the codebase.

```bash
git clone -b dev/64bit https://github.com/prasoonpatidar/rpi-zero-setup.git
cd rpi-zero-setup/network
```

## Step 6: Setup Network Services

Set up the hostname and auto-hotspot services.

```bash
# Make executable
chmod +x setup_hostname.sh connect_wifi.py

# Install Services
sudo cp setup_hostname.service /etc/systemd/system/
sudo cp connect_wifi.service /etc/systemd/system/

# Enable & Start
sudo systemctl enable setup_hostname.service connect_wifi.service
sudo systemctl start connect_wifi.service
sudo systemctl start setup_hostname.service
```
*Note: The device might reboot to apply the hostname.*

---

## Step 7: Hardware Setup

### Connecting the Boards

To assemble the hardware stack, place the Raspberry Pi Zero onto an extra tall GPIO header and mount the SenseHAT on top, ensuring it is pushed down completely. Attach a standard Pi GPIO header to the remaining exposed pins and mount the Whisplay HAT on top of it. You may also use a case (link provided below) to help keep the Pi cool. Ensure all ribbon cables are seated with the correct orientation (Blue/Black side facing back).

Connect the Camera Module 3 to the CSI port on the Pi Zero. Note that for the Pi Zero, you will need a specific camera cable where one side is narrower than the other. Gently lift the locking clip, insert the ribbon cable with the silver contacts facing the board, and press the clip down to secure it. Repeat the process on the camera module side, ensuring the cable is properly seated and not twisted.

### Purchase Links
- Pi Zero 2W: [Raspberry Pi](https://www.raspberrypi.com/products/raspberry-pi-zero-2-w/)
- Whisplay HAT: [PiSugar](https://www.pisugar.com/products/whisplay-hat-for-pi-zero-2w-audio-display)
- Camera Module 3: [Raspberry Pi](https://www.raspberrypi.com/products/camera-module-3/)
- Pi Case: [GeekPi](https://www.amazon.com/Raspberry-iUniker-Aluminum-Passive-Adapter/dp/B09XK36QNB?sr=8-3)

All the above components are available on amazon too, with multiple sellers. You should search to find best price for your region.

## Step 8: server Setup

Now you must install and enable the servers for the sensing kit.

### 1. IMU Server
*   **Location**: `sensing/sensehat_c/imu/lgpio/server`
*   **Description**: high-rate C++ TCP server for accelerometer/gyroscope.
*   **Setup**:
    See **[IMU Server README](sensing/sensehat_c/imu/lgpio/server/README.md)** for compilation and service installation.

### 2. Camera Server
*   **Location**: `sensing/picam3/server`
*   **Description**: H.264 streaming server using libcamera.
*   **Setup**:
    See **[Camera Server README](sensing/picam3/server/README.md)**.
    ```bash
    cd ~/rpi-zero-setup/sensing/picam3/server
    make
    sudo make install
    sudo systemctl enable camera_server
    sudo systemctl start camera_server
    ```

### 3. Pose Estimation
*   **Location**: `sensing/picam3/pose`
*   **Description**: MoveNet pose estimation server (Python).
*   **Setup**:
    See **[Pose README](sensing/picam3/pose/README.md)**.
    *   Requires `camera_server` to be running.
    *   Install dependencies and model.
    *   Install systemd service (`pose_server.service`).

### 4. Audio & Display (WhisPlay)
*   **Location**: `sensing/Whisplay/server`
*   **Description**: Servers for the WhisPlay HAT display and audio.
*   **Setup**:
    See **[Whisplay Server README](sensing/Whisplay/server/README.md)**.
    *   **Driver**: First install the WM8960 driver (`sensing/Whisplay/Driver/install_wm8960_drive.sh`).
    *   **Services**: Install `display_server.service` and `audio_server.service`.

---

## Verification

Once all services are installed, you can check their status:

```bash
sudo systemctl status imu_server camera_server pose_server audio_server display_server
```

For connecting to these servers from your computer/client, refer to the **[Backend README](backend/README.md)**.
