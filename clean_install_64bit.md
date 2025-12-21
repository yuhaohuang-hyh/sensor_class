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


## Step 5: Setup Wifi AP (Optional)


