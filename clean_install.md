# This is script for clean installation of Raspberry Pi (on Macbook)

## Step 1: Download Raspberry Pi Imager v2.0.0
- Download Raspberry Pi Imager from [Raspberry Pi website](https://www.raspberrypi.com/software/)
- Install Raspberry Pi Imager
- Open Raspberry Pi Imager

## Step 2: Flash SD Card

- Insert SD card into your computer using card reader
- Open Raspberry Pi Imager
- Select `RASPBERRY Pi ZERO 2 W` from **Device**
- Select `Raspberry Pi OS (64-bit)` from **OS**
- Select your SD card from **Storage**
- In Customization
   - add `pi` as hostname
   - set localization parameters
   - add username (`pi`) and password (`abc029`) for pi access
- If there is a pop for keychain access, say `no`
- In `Choose WiFi` , choose `OPEN NETWORK` and set SSID to `CMU-DEVICE` 
    - You can also choose your private wifi network (switch to SECURE NETWORK and add SSID and Password for your WiFi)
- In `SSH Authentication`, by default, choose `Use password authentication`
- Do not enable `Raspberry Pi Connect`
    - This can be used for personal device, you can [look here](https://www.raspberrypi.com/software/connect/) for more details.
- `Start Write` (Make sure the SD card is selected correctly, and confirm erase)


## Step 3: Enable usd-gadget with first connection

This part of setup is inspired from this github repository [rpi-usb-gadget](https://github.com/raspberrypi/rpi-usb-gadget?tab=readme-ov-file#using-raspberry-pi-imager)


> **💡 Note:**  
> For this step, you might need to connect your Raspberry Pi to a keyboard and display, then power it on, connect it with wifi network manually(or using nmtui). Open a terminal on the Pi to enter the following commands.

```bash
$ sudo apt update
$ sudo apt install rpi-usb-gadget # for pi imager v2.0.2 and above, it is already installed
$ sudo rpi-usb-gadget on
Turning on USB Gadet mode
Reboot to apply changes
$ reboot
```


## Step 4: Setup RNDIS Gadget Network on macOS
Follow these steps for detailed setup. By default, the USB Gadget is in Automatic (shared) mode, so these steps are typically all you need. To find your Pi’s IP, try <code>ping raspberrypi.local</code> from your Mac, then connect using <code>ssh pi@raspberrypi.local</code> (or with the discovered IP).</summary>


### Step 4a: MAC OS Setup
<details>
<summary>
1. For more details on macOS setup, follow here.
</summary>

1. **Connect the Raspberry Pi to your MacBook via USB**  
   Use a good-quality USB cable to connect your Raspberry Pi’s USB OTG port to your Mac.

2. **Power on the Raspberry Pi**  
   Boot the Pi as usual and ensure the USB gadget mode has been enabled (using `rpi-usb-gadget on`).

3. **Open Network Preferences on your Mac (macOS 14/Tahoe 26.2 or later)**  
   - Go to **System Settings** > **Network**
   - Look for a new interface, typically called something like `RNDIS/Ethernet Gadget` or `USB Ethernet`.

4. **Set the Interface to Use DHCP**  
   - Select the Gadget interface from the menu.
   - Set `Configure IPv4` to `Using DHCP` (not "Manually").
   - Click **Apply**.
   - After a few seconds, your Mac should automatically receive an IP address assigned by the Raspberry Pi.  
     - The specific IP address will depend on the configuration of the USB gadget and your network environment—it will not always be `10.12.194.x`.

   - **Note:**  
     You can use the `ifconfig` command in Terminal to check which IP address has been assigned to your Mac's USB interface. Look for the interface named something like `enX` or `RNDIS/Ethernet Gadget`.

5. **Connect via SSH to the Pi Gadget IP**  
   - To find the Raspberry Pi’s IP address on this USB network, check the "Router" or "Gateway" entry for the interface in your Mac's Network settings, or use `ifconfig` to review assigned addresses.
   - On your Mac, open Terminal and connect to the Pi using its actual IP address. For example:
     ```bash
     ssh pi@<raspberry_pi_ip>
     ```
     - Replace `<raspberry_pi_ip>` with the correct IP address (such as `10.12.194.1`, `192.168.137.1`, or another value depending on your setup).
     - The default username is `pi`, and use the password you set previously.
     - You can also use `pi@raspberrypi.local` as this hostname is configured by default.

> **Note:**  
> The Raspberry Pi is acting as a DHCP server, so your Mac automatically gets a matching IP in the `10.12.194.x` range.  
> This is the normal "shared" mode; in "host" mode, the interface can be configured to bridge to your Mac’s active network, allowing the Raspberry Pi to use your Mac’s network connection as a gateway. The new `rpi-usb-gadget` scripts can also automatically detect this configuration.

> **Troubleshooting:**  
> - If the USB interface or IP does not appear, try unplugging and replugging the USB cable, or rebooting both devices.
> - Double-check that the `rpi-usb-gadget` service is **on** and the Pi is fully booted.
> - On your Mac, ensure Firewall or security software is not blocking network access.

Now your Mac and Pi are directly connected via USB, and you can SSH into your Pi without needing WiFi or Ethernet!

</details>

### Step 4b: Linux Setup
<details>
<summary>
2. For more details on Linux setup, follow here.
</summary>
</details>

### Step 4c: Windows Setup
<details>
<summary>
3. For more details on Windows setup, follow here.
</summary>
</details>

## Step 5: Clone Development Repository

> **Note:** All next steps will require custom code from our development repository to proceed.


- Clone the repository in root dir
```bash
git clone -b dev/64bit https://github.com/prasoonpatidar/rpi-zero-setup.git
cd rpi-zero-setup/network
```


## Step 6: Setup Network Services

Now we'll set up the network services on your Raspberry Pi. There are two services:

1. `setup_hostname.service`: This service will change the network hostname to `rpi-<MAC_ADDRESS>` (MAC address without colons) based on the wlan0 MAC address for easy identification on the network. This service may reboot your Pi once to apply the hostname changes.
2. `connect_wifi.service`: This service will broadcast a WiFi hotspot with SSID `RPI-Zero (<MAC_ADDRESS>)` (MAC address without colons), which can be connected from any device to remotely set up WiFi credentials.

```bash
# Make custom scripts executable
chmod +x /home/pi/rpi-zero-setup/network/setup_hostname.sh
chmod +x /home/pi/rpi-zero-setup/network/connect_wifi.py

# Copy services to /etc/systemd/system
sudo cp /home/pi/rpi-zero-setup/network/setup_hostname.service /etc/systemd/system/
sudo cp /home/pi/rpi-zero-setup/network/connect_wifi.service /etc/systemd/system/

# Enable services
sudo systemctl enable setup_hostname.service
sudo systemctl enable connect_wifi.service

# Start services
sudo systemctl start connect_wifi.service
sudo systemctl start setup_hostname.service # as soon as you will start this, the device will reboot itself.
```

The `setup_hostname.service` might reboot your RPI once to set the correct hostname. Once it has successfully rebooted, you can connect to RPI using `ssh pi@rpi-<MAC_ADDRESS>.local` with your password.

For connection over WiFi, connect your phone or computer to the WiFi hotspot named like `RPI-Zero (<MAC_ADDRESS>)`. The WiFi-Connect setup page should pop up automatically; if it doesn't, open `http://192.168.42.5:80` in your browser. Use the page to enter your WiFi credentials. If the Pi connects successfully to your WiFi network, the access point will disappear; if it fails, it will restart and you can try again.


## Step 7: Setup SenseHat C

For detailed setup instructions, please refer to the [SenseHat C README](sensing/sensehat_c/README.md).

The setup involves:
1. **Setting up Python environment** using `uv` with system site packages
2. **Enabling I2C interface** via `raspi-config`
3. **Running sensing modules** by navigating to each module folder and executing `python run.py`

The SenseHat C includes the following sensors:
- Temperature and humidity sensor (`temp_humidity/`)
- Pressure sensor with temperature values (`pressure/`)
- IMU with accelerometer, gyroscope, and magnetometer (`imu/`)
- Color sensor (`color/`)
- Analog-to-digital converter for pins AIN0 to AIN3 (`analog2digital/`)

Each module can be run independently. See the [README](sensing/sensehat_c/README.md) for complete setup and usage instructions.

