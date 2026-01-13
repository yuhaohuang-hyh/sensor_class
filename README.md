# RPI-Zero Setup

Please find the instructions for clean installation at [clean_install.md](clean_install.md).

This document is for setting up a Raspberry Pi Zero W with a pre-configured image.

Please download compressed image from here and decompress it: https://drive.google.com/drive/folders/1_6Bl9Kldbj5oUxRexXIPu1CGcvu-1p7k?usp=sharing


> If you are getting an assembled kit in 17722 class, you can skip 1 & 2. You will get the pre-configured image on a microSD card connected to the pi zero 2w inside kit. First setup the RNDIS/Ethernet Gadget on your computer and then ssh into the pi zero 2w using `ssh pi@10.12.194.1` (password: `abc029`).

```bash
$ tar -xvf rpizero_sensingsystems_v<version>.tar.gz
```

## Step 1: Download Raspberry Pi Imager 
- Download Raspberry Pi Imager from [Raspberry Pi website](https://www.raspberrypi.org/software/)
- Install Raspberry Pi Imager
- Open Raspberry Pi Imager

## Step 2: Flash SD Card

- Insert SD card into your computer using card reader
- Open Raspberry Pi Imager
- Select `RASPBERRY Pi ZERO 2 W` from **Raspberry Pi Device**
- Select `custom image` from **Operating System**
  - Use the downloaded, uncompressed image (e.g. `rpizero_sensingsystems_img_v<version>.img`)
- Select your SD card from **Storage**
- Press "Next"
- Select **NO** for OS Customization and wait for the image to be written to the SD card

## Step 3: SSH into the device

- Connect the Raspberry Pi Zero to your computer via USB.
- Make sure to use the second port (from the top corner) of the pi zero 2w. It has a bigger opening in the case.

## Step 3a:(MACOS) Configure RNDIS/Ethernet Gadget on your MACOS

- Open System Preferences -> Network
- Check if `RNDIS/Ethernet Gadget` is visible in the panel
- Go to details, TCP/IP tab and configure the IPv4 manually:
  - Configure IPv4: Manually
  - IP Address: `10.12.194.2`
  - Subnet Mask: `255.255.255.0`
  - Leave the Router field empty
- Go to details, DNS tab and Add the DNS manually:
  - DNS Server: `8.8.8.8`
- Click Apply/Ok

## Step 3b: (LINUX) Configure RNDIS/Ethernet Gadget on Linux

- Connect the Raspberry Pi Zero to your Linux machine via USB
- The device should appear as a new network interface (e.g., `usb0` or `enp0s*`)
- Find the interface name using:
  ```bash
  $ ip link show
  ```
- Configure the interface with a static IP:
  ```bash
  $ sudo ip addr add 10.12.194.2/24 dev <interface_name>
  $ sudo ip link set <interface_name> up
  ```
- To make the configuration persistent, you can use NetworkManager:
  ```bash
  $ nmcli con add type ethernet con-name "RPi-Zero" ifname <interface_name> ipv4.addresses 10.12.194.2/24 ipv4.method manual
  $ nmcli con up "RPi-Zero"
  ```
- Alternatively, add to `/etc/network/interfaces`:
  ```
  allow-hotplug <interface_name>
  iface <interface_name> inet static
      address 10.12.194.2
      netmask 255.255.255.0
  ```

## Step 3c: (WINDOWS) Configure RNDIS/Ethernet Gadget on Windows

> **Note:** Windows 10/11 should automatically detect the RNDIS gadget. If not, you may need to install drivers manually.

### Automatic Detection (Windows 10/11)
- Connect the Raspberry Pi Zero to your Windows machine via USB
- Windows should automatically install the RNDIS driver
- Open **Settings → Network & Internet → Ethernet**
- Look for a new Ethernet adapter (e.g., "Ethernet 2" or "USB Ethernet/RNDIS Gadget")

### Manual Driver Installation (if needed)
1. Open **Device Manager** (right-click Start → Device Manager)
2. Look for an unknown device or "USB Serial Device" under "Ports" or "Other devices"
3. Right-click the device → **Update driver**
4. Select **Browse my computer for drivers**
5. Select **Let me pick from a list of available drivers**
6. Choose **Network adapters** → **Microsoft** → **Remote NDIS Compatible Device**
7. Click **Next** and complete the installation

### Configure Static IP
1. Open **Control Panel → Network and Sharing Center → Change adapter settings**
2. Right-click the RNDIS adapter → **Properties**
3. Select **Internet Protocol Version 4 (TCP/IPv4)** → **Properties**
4. Select **Use the following IP address**:
   - IP Address: `10.12.194.2`
   - Subnet Mask: `255.255.255.0`
   - Leave Default Gateway empty
5. Select **Use the following DNS server addresses**:
   - Preferred DNS server: `8.8.8.8`
6. Click **OK** to apply

## Step 4: Power On and try to connect with the device via SSH

- The device may take a few minutes, and boot up multiple times. 
- Wait till you see a stable green light on the Raspberry Pi Zero W
- Connect to the Raspberry Pi Zero W using USB cable
  - Your should see device as `RNDIS/Ethernet Gadget` connected in your network settings.
  - You can access the device using SSH: `ssh pi@10.12.194.1` (password: `abc029`)
  - Login and change the password using `passwd` command

## Step 5: Configure WiFi

- Open your phone and connect to the WiFi network `RPI-Zero (<macaddress>)` hotspot. 
- This will automatically open a page to configure the WiFi network.
- Enter the WiFi SSID and Password and click `Save`
- The device will connect to wifi in few seconds.
- You can now access the device using SSH over WiFi: `ssh pi@rpi-<macaddress>` (password: `abc029`)

If the page does not open automatically, you can open the page manually by visiting `http://192.168.42.5:80` when connected to RPI hotspot


# Documentation

For detailed documentation on specific components, refer to the following:

### Sensing (Raspberry Pi Side)

These run on the Raspberry Pi and stream sensor data over TCP.

- **[SenseHat C Setup](sensing/sensehat_c/README.md)** — Python environment setup, I2C configuration, and running individual sensing modules (temperature, pressure, IMU, color, ADC). Includes systemd service setup for the IMU server.

- **[IMU TCP Server](sensing/sensehat_c/imu/lgpio/server/README.md)** — High-performance C-based TCP server that streams JSON-formatted IMU data (accelerometer, gyroscope, magnetometer, orientation) at 500-1000Hz.

- **[Camera Server](sensing/picam3/server/README.md)** — Hardware-accelerated H.264 streaming server using libcamera. Always-running camera design at 640×480@15fps with simple START/STOP/DISCONNECT protocol.

- **[Pose Estimation Server](sensing/picam3/pose/README.md)** — MoveNet Lightning pose estimation that detects 17 body keypoints. Includes live demo and TCP server (port 8766) that streams pose data as JSON.

### Backend (Client Side)

These run on your computer and connect to the Pi's servers to visualize and process sensor data.

- **[IMU Client & UI](backend/README.md)** — Real-time IMU visualization using Dear PyGui. Thread-safe TCP client with modular signal processing framework for student assignments.

- **[Camera Client](backend/camera/README.md)** — Camera streaming client with PyAV H.264 decoding. Includes Dear PyGui UI and vision processor framework for real-time frame analysis.

- **[IMU Signal Processors](backend/imu/processors/README.md)** — Create custom signal filters that transform raw IMU data. Use the `@register_processor` decorator to add filters that return x, y, z values for plotting.

- **[Camera Vision Processors](backend/camera/processors/README.md)** — Create custom vision processors (edge detection, motion detection, etc.) using the `@register_processor` decorator.

- **[Pose Client](backend/pose/README.md)** — Client for receiving MoveNet pose keypoints. Same interface pattern as IMU and camera clients for easy integration.

### Installation

- **[clean_install.md](clean_install.md)** — Step-by-step guide for a fresh Raspberry Pi OS installation, USB gadget setup, network configuration, and repository cloning.

---

# Contact

For any queries or help, you can contact me at [prasoonpatidar@cmu.edu](mailto:prasoonpatidar@cmu.edu) or create an issue in the repository. I will try to respond as soon as possible.
