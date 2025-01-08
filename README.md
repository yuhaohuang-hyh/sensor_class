# RPI-Zero Setup

Please find the instructions for clean installation at [clean_install.md](clean_install.md).

This document is for setting up a Raspberry Pi Zero W with a pre-configured image.

Please download compressed image from here and decompress it: https://drive.google.com/drive/folders/1_6Bl9Kldbj5oUxRexXIPu1CGcvu-1p7k?usp=sharing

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

## Step 3a:(MACOS) Configure RNDIS/Ethernet Gadget on your MACOS

- Open System Preferences -> Network
- Check if `RNDIS/Ethernet Gadget` is visible in the panel
- Go to details, TCP/IP tab and configure the IPv4 manually:
  - Configure IPv4: Manually
  - IP Address: `192.168.11.1`
  - Subnet Mask: `255.255.255.0`
  - Leave the Router field empty
- Go to details, DNS tab and Add the DNS manually:
  - DNS Server: `8.8.8.8`
- Click Apply/Ok

## Step 3b:(MACOS) Configure RNDIS/Ethernet Gadget on your MACOS

## Step 3: Insert SD Card into Raspberry Pi Zero W and Power On

- The device may take a few minutes, and boot up multiple times. 
- Wait till you see a stable green light on the Raspberry Pi Zero W
- Connect to the Raspberry Pi Zero W using USB cable
  - Your should see device as `RNDIS/Ethernet Gadget` connected in your network settings.
  - You can access the device using SSH: `ssh pi@192.168.11.2` (password: `abc029`)
  - Login and change the password using `passwd` command

## Step 4: Configure WiFi

- Open your phone and connect to the WiFi network `RPI-Zero (<macaddress>)` hotspot. 
- This will automatically open a page to configure the WiFi network.
- Enter the WiFi SSID and Password and click `Save`
- The device will connect to wifi in few seconds.
- You can now access the device using SSH over WiFi: `ssh pi@rpi-<macaddress>` (password: `abc029`)

If the page does not open automatically, you can open the page manually by visiting `http://192.168.42.5:80` when connected to RPI hotspot


# Contact

For a clean installation, please refer to [clean_install.md](clean_install.md).

For any queries or help, you can contact me at [prasoonpatidar@cmu.edu](mailto:prasoonpatidar@cmu.edu) or create an issue in the repository. I will try to respond as soon as possible.
