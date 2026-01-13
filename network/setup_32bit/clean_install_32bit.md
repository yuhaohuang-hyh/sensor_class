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
   - add username and password for pi access
- Press "Next"

### Step 2.1: Edit configurations for hostname, wifi and ssh

- You will see a prompt "_Would you like to apply OS customization settings_", Choose Edit Settings and add the following configurations:
  - In General:
    - Set `Hostname` to `raspberrypi`
    - Set `Username` to `pi`
    - Set `Password` to <YOUR_PASSWORD>
    - For wireless LAN
      - Set `Wirelass LAN country` to `US`
      - Set `SSID` to your wifi name
      - Set `Password` to your wifi password
    - Set locale settings as per your requirement
  - In Services
    - Enable `SSH` with password authentication
  - In Options
    - disable `Enable Telemetry`

- Proceed with SD card flashing by pressing "Next"

Wait for the flashing to complete. Once the flashing is complete, you will see a prompt to remove the SD card. Remove the SD card and reinsert it to your computer.

## Step 3: Configure Ethernet over USB on SD Card.

- Open the SD card (shown as bootfs) in file explorer
- Update `config.txt` file by adding `dtoverlay=dwc2` at the end of the file.
<details>
  <summary>Here is complete config.txt file</summary>

  ```bash
  # For more options and information see
  # http://rptl.io/configtxt
  # Some settings may impact device functionality. See link above for details

  # Uncomment some or all of these to enable the optional hardware interfaces
  #dtparam=i2c_arm=on
  #dtparam=i2s=on
  #dtparam=spi=on

  # Enable audio (loads snd_bcm2835)
  dtparam=audio=on

  # Additional overlays and parameters are documented
  # /boot/firmware/overlays/README

  # Automatically load overlays for detected cameras
  camera_auto_detect=1

  # Automatically load overlays for detected DSI displays
  display_auto_detect=1

  # Automatically load initramfs files, if found
  auto_initramfs=1

  # Enable DRM VC4 V3D driver
  dtoverlay=vc4-kms-v3d
  max_framebuffers=2

  # Don't have the firmware create an initial video= setting in cmdline.txt.
  # Use the kernel's default instead.
  disable_fw_kms_setup=1

  # Disable compensation for displays with overscan
  disable_overscan=1

  # Run as fast as firmware / board allows
  arm_boost=1

  [cm4]
  # Enable host mode on the 2711 built-in XHCI USB controller.
  # This line should be removed if the legacy DWC2 controller is required
  # (e.g. for USB device mode) or if USB support is not required.
  otg_mode=1

  [cm5]
  dtoverlay=dwc2,dr_mode=host

  [all]
  # New line for enabling ethernet via usb
  dtoverlay=dwc2
```
</details>

- update `cmdline.txt` file by adding `modules-load=dwc2,g_ether` after `rootwait`
- Do not add any additional spaces or new lines, just a single space after `rootwait` and then add `modules-load=dwc2,g_ether`
- Save and close the file

<details>
  <summary>Here is complete cmdline.txt file</summary>

  ```bash
  console=serial0,115200 console=tty1 root=PARTUUID=8793bfd3-02 rootfstype=ext4 fsck.repair=yes rootwait modules-load=dwc2,g_ether quiet init=/usr/lib/raspberrypi-sys-mods/firstboot splash plymouth.ignore-serial-consoles cfg80211.ieee80211_regdom=US systemd.run=/boot/firstrun.sh systemd.run_success_action=reboot systemd.unit=kernel-command-line.target
  ```
</details>

- Open `firstrun.sh`, and add the following lines right before the remove file (`rm ...`) command:

```bash
mkdir -p /etc/network/interfaces.d
cat << EOF > /etc/network/interfaces.d/usb0
auto usb0
allow-hotplug usb0
iface usb0 inet static
    address 192.168.11.2
    netmask 255.255.255.0
    gateway 192.168.2.1
EOF
```

<details>
    <summary>Here is complete firstrun.sh file</summary>

```bash
#!/bin/bash

set +e

CURRENT_HOSTNAME=`cat /etc/hostname | tr -d " \t\n\r"`
if [ -f /usr/lib/raspberrypi-sys-mods/imager_custom ]; then
   /usr/lib/raspberrypi-sys-mods/imager_custom set_hostname raspberrypi
else
   echo raspberrypi >/etc/hostname
   sed -i "s/127.0.1.1.*$CURRENT_HOSTNAME/127.0.1.1\traspberrypi/g" /etc/hosts
fi
FIRSTUSER=`getent passwd 1000 | cut -d: -f1`
FIRSTUSERHOME=`getent passwd 1000 | cut -d: -f6`
if [ -f /usr/lib/raspberrypi-sys-mods/imager_custom ]; then
   /usr/lib/raspberrypi-sys-mods/imager_custom enable_ssh
else
   systemctl enable ssh
fi
if [ -f /usr/lib/userconf-pi/userconf ]; then
   /usr/lib/userconf-pi/userconf 'pi' '$5$UPeVcCVrPX$kJjRJcFCihMIT4s5FB3atmU3fX71eSy6phYpV.QLhb7'
else
   echo "$FIRSTUSER:"'$5$UPeVcCVrPX$kJjRJcFCihMIT4s5FB3atmU3fX71eSy6phYpV.QLhb7' | chpasswd -e
   if [ "$FIRSTUSER" != "pi" ]; then
      usermod -l "pi" "$FIRSTUSER"
      usermod -m -d "/home/pi" "pi"
      groupmod -n "pi" "$FIRSTUSER"
      if grep -q "^autologin-user=" /etc/lightdm/lightdm.conf ; then
         sed /etc/lightdm/lightdm.conf -i -e "s/^autologin-user=.*/autologin-user=pi/"
      fi
      if [ -f /etc/systemd/system/getty@tty1.service.d/autologin.conf ]; then
         sed /etc/systemd/system/getty@tty1.service.d/autologin.conf -i -e "s/$FIRSTUSER/pi/"
      fi
      if [ -f /etc/sudoers.d/010_pi-nopasswd ]; then
         sed -i "s/^$FIRSTUSER /pi /" /etc/sudoers.d/010_pi-nopasswd
      fi
   fi
fi
if [ -f /usr/lib/raspberrypi-sys-mods/imager_custom ]; then
   /usr/lib/raspberrypi-sys-mods/imager_custom set_wlan 'ASUS' 'daaa9acb188f8907dfd5eba114c4a18be81eaddc787223faf965961cd193c420' 'US'
else
cat >/etc/wpa_supplicant/wpa_supplicant.conf <<'WPAEOF'
country=US
ctrl_interface=DIR=/var/run/wpa_supplicant GROUP=netdev
ap_scan=1

update_config=1
network={
	ssid="ASUS"
	psk=daaa9acb188f8907dfd5eba114c4a18be81eaddc787223faf965961cd193c420
}

WPAEOF
   chmod 600 /etc/wpa_supplicant/wpa_supplicant.conf
   rfkill unblock wifi
   for filename in /var/lib/systemd/rfkill/*:wlan ; do
       echo 0 > $filename
   done
fi
if [ -f /usr/lib/raspberrypi-sys-mods/imager_custom ]; then
   /usr/lib/raspberrypi-sys-mods/imager_custom set_keymap 'us'
   /usr/lib/raspberrypi-sys-mods/imager_custom set_timezone 'America/New_York'
else
   rm -f /etc/localtime
   echo "America/New_York" >/etc/timezone
   dpkg-reconfigure -f noninteractive tzdata
cat >/etc/default/keyboard <<'KBEOF'
XKBMODEL="pc105"
XKBLAYOUT="us"
XKBVARIANT=""
XKBOPTIONS=""

KBEOF
   dpkg-reconfigure -f noninteractive keyboard-configuration
fi
mkdir -p /etc/network/interfaces.d # New Lines from here
cat << EOF > /etc/network/interfaces.d/usb0
auto usb0
allow-hotplug usb0
iface usb0 inet static
    address 192.168.11.2
    netmask 255.255.255.0
    gateway 192.168.11.1
EOF # New Lines till here
rm -f /boot/firstrun.sh
sed -i 's| systemd.run.*||g' /boot/cmdline.txt
exit 0
```
</details>

- Safely eject the SD card from your computer


# Step 4: Boot Raspberry Pi and Setup USB over Ethernet connection with your computer

- Insert the SD card into Raspberry Pi
- Connect Raspberry Pi to your computer using USB cable (use the "USB" port, and not "PWR" port)
- Wait for booting to finish (Usually happens when the led light stops blinking, or blinks at a slower rate)

## 4.1: Connect to Raspberry Pi via pre-configured Wifi

- Test if RPI is up and running by pinging `raspberrypi` in terminal
- Connect to Raspberry Pi via SSH using `ssh pi@raspberrypi` with password <YOUR_PASSWORD>

## 4.2: Check if all the modules are loaded

- Run `lsmod | grep g_ether` to check if `g_ether` module is loaded
```bash
g_ether                12288  0
usb_f_rndis            28672  2 g_ether
u_ether                20480  3 usb_f_ecm,g_ether,usb_f_rndis
libcomposite           65536  4 usb_f_ecm,u_ether,g_ether,usb_f_rndis 
```
- Run `lsmod | grep dwc2` to check if `dwc2` module is loaded
```bash
dwc2                  172032  0
roles                  16384  1 dwc2
```
- If the modules are not loaded, run `sudo modprobe dwc2` and `sudo modprobe g_ether` to load the modules
- Run `lsmod | grep g_ether` and `lsmod | grep dwc2` to check if the modules are loaded
- If the modules are loaded, you should see the module names in the output
- Check if the USB Ethernet interface is visible by running `ifconfig -a`. here is the output you should see:

```bash
lo: flags=73<UP,LOOPBACK,RUNNING>  mtu 65536
        inet 127.0.0.1  netmask 255.0.0.0
        inet6 ::1  prefixlen 128  scopeid 0x10<host>
        loop  txqueuelen 1000  (Local Loopback)
        RX packets 18  bytes 2184 (2.1 KiB)
        RX errors 0  dropped 0  overruns 0  frame 0
        TX packets 18  bytes 2184 (2.1 KiB)
        TX errors 0  dropped 0 overruns 0  carrier 0  collisions 0

usb0: flags=4098<BROADCAST,MULTICAST>  mtu 1500
        ether 1a:75:c2:2d:2d:63  txqueuelen 1000  (Ethernet)
        RX packets 0  bytes 0 (0.0 B)
        RX errors 0  dropped 0  overruns 0  frame 0
        TX packets 0  bytes 0 (0.0 B)
        TX errors 0  dropped 0 overruns 0  carrier 0  collisions 0

wlan0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1500
        inet 192.168.1.133  netmask 255.255.255.0  broadcast 192.168.1.255
        inet6 fe80::a336:7181:92b6:de1e  prefixlen 64  scopeid 0x20<link>
        ether 2c:cf:67:a7:a1:e5  txqueuelen 1000  (Ethernet)
        RX packets 11903  bytes 16317822 (15.5 MiB)
        RX errors 0  dropped 0  overruns 0  frame 0
        TX packets 5541  bytes 629847 (615.0 KiB)
        TX errors 0  dropped 0 overruns 0  carrier 0  collisions 0
```

## 4.3: Assign static IP to USB Ethernet interface

- Run `sudo ifconfig usb0 192.168.11.2 netmask 255.255.255.0`
- Run `ifconfig usb0` to check if the IP is assigned to the interface
```bash
usb0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1500
        inet 192.168.11.2  netmask 255.255.255.0  broadcast 192.168.11.255
        inet6 fe80::1875:c2ff:fe2d:2d63  prefixlen 64  scopeid 0x20<link>
        ether 1a:75:c2:2d:2d:63  txqueuelen 1000  (Ethernet)
        RX packets 42  bytes 12597 (12.3 KiB)
        RX errors 0  dropped 0  overruns 0  frame 0
        TX packets 29  bytes 3663 (3.5 KiB)
        TX errors 0  dropped 0 overruns 0  carrier 0  collisions 0
```
## 4.4: Configure RNDIS/Ethernet Gadget on your MACOS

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

## 4.5: Test the connection

- Turn off the wifi on your computer
- Run `ping raspberrypi.local` in terminal
- You should see the ping response from Raspberry Pi with IP 192.168.11.2
```bash
PING raspberrypi.local (192.168.11.2): 56 data bytes
64 bytes from 192.168.11.2: icmp_seq=0 ttl=64 time=3.968 ms
64 bytes from 192.168.11.2: icmp_seq=1 ttl=64 time=1.033 ms
64 bytes from 192.168.11.2: icmp_seq=2 ttl=64 time=1.000 ms
64 bytes from 192.168.11.2: icmp_seq=3 ttl=64 time=0.977 ms
^C
--- raspberrypi.local ping statistics ---
4 packets transmitted, 4 packets received, 0.0% packet loss
round-trip min/avg/max/stddev = 0.977/1.744/3.968/1.284 ms
```
- If you see the ping response, you have successfully configured Raspberry Pi for USB over Ethernet
- Now login to Raspberry Pi using `ssh pi@raspberrypi.local` with password <YOUR_PASSWORD>. You should be able to login to Raspberry Pi


# Step 5: Install pre-built scripts from our repository

- Clone the repository in root dir
```bash
git clone https://github.com/prasoonpatidar/rpi-zero-setup.git
cd rpi-zero-setup/network
```


## 5.1 Setup network services
Next, we copy network related `systemctl` services to `/etc/systemd/system` and enable them.

There are two linux services, one for usb over ethernet and another for wifi discovery and connection 

1. `connect_usb.service`: This service will enable USB over Ethernet connection between Raspberry Pi and your computer without manual setup at every boot. It also changes network hostname to rpi-<MAC_ADDRESS> (mac address is without colon) for easy identification on network. 
2. `connect_wifi.service`: This service will broadcast a wifi hotspot with SSID `RPI-Zero (<MAC_ADDRESS>)` (mac address is without colon), which can be connected from any device, and remotely setup wifi.

```bash
# Make custom scripts executable 
chmod +x /home/pi/rpi-zero-setup/network/connect_usb.sh
chmod +x /home/pi/rpi-zero-setup/network/connect_wifi.py

# Copy services to /etc/systemd/system
sudo cp /home/pi/rpi-zero-setup/network/connect_usb.service /etc/systemd/system/
sudo cp /home/pi/rpi-zero-setup/network/connect_wifi.service /etc/systemd/system/

# Enable services
sudo systemctl enable connect_usb.service
sudo systemctl enable connect_wifi.service

# Start services
sudo systemctl start connect_usb.service
sudo systemctl start connect_wifi.service

# Reboot your pi for services to take effect.
sudo reboot now
```

The `connect_usb.service` might reboot your RPI a few times to set correct hostname. once it is successfully rebooted, you can connect to RPI using `ssh pi@rpi-<MAC_ADDRESS>.local` with password <YOUR_PASSWORD>.

For connection over wifi, connect your phone to the wifi hotspot `RPI-Zero` and the `Wifi-Connect` page should automatically open. If not, you can manually open it at `192.168.42.5:80` in your browser. Follow the instructions to add your wifi credentials. If connected, the access point will disappear, and if not connected, it will restart on its own.

# 5.2: Setup python environment & Customize Bashrc

The bookworm os do not support direct installation of custom packages in system python. So, we will create a virtual environment and make it default. To do that, enter following code in `.bashrc` file. There are further customization that are needed to support students in their development environment.

All these customizations are available in `rpi-zero-setup/.bashrc_sensingsystems` script. To enable this at bootup, you can add the following lines in `.bashrc` file.
```bash
$ nano ~/.bashrc
# Add the following lines at the end of the file
chmod +x /home/pi/rpi-zero-setup/.bashrc_sensingsystems
source /home/pi/rpi-zero-setup/.bashrc_sensingsystems
# save and run the source command
$ source ~/.bashrc
```

One rebooted, you should see the virtual environment activated by default. You can check the python path by running `which python` in terminal. It should point to the virtual environment python path.

## 5.3: Install basic packages

We have created a script to install basic packages for development. You can run the following command to install the packages.

```bash
$ chmod +x /home/pi/rpi-zero-setup/install_packages.sh
$ sudo /home/pi/rpi-zero-setup/install_packages.sh # system packages
$ pip install -r /home/pi/rpi-zero-setup/requirements.txt # python packages
```

## 5.4: Integrate Sensors with RPI

We have integrated the support for various i2c sensors from [adafruit](https://www.adafruit.com/) and [waveshare](https://www.waveshare.com/wiki/Sense_HAT_(B)). You can follow the scripts at `rpi-zero-setup/sensing/adafruit_i2c` and `rpi-zero-setup/sensing/sensehat_c` for more information.

## Step 6: Create custom RPI image for deploying your project

To create backup img for your RPI setup, you can use image-utils along with rpi-zero-setup repository.

```bash
# Install the image utils

$ cd /home/pi/rpi-zero-setup/RonR-RPI-image-utils
$ sudo install --mode=755 image-* /usr/local/sbin

# Create backup image with path as /mnt/<your_image_name>.img. Make sure you only create image in /mnt/ folder, any other folder is not allowed
$ sudo image-backup # follow the instructions

Image file to create? /mnt/<your_image_name>.img

Initial image file ROOT filesystem size (MB) [2317]? 2400

Added space for incremental updates after shrinking (MB) [0]? 200

Create /mnt/<your_image_name>.img (y/n)?y
```

This will take a while, but create a backup img of your current setup. You can use this img to flash any other RPI with the same setup.
For more details, check the [RonR-RPI-image-utils](https://github.com/seamusdemora/RonR-RPi-image-utils) for documentation & support.

# Contact

For any queries or help, you can contact me at [prasoonpatidar@cmu.edu](mailto:prasoonpatidar@cmu.edu) or create an issue in the repository. I will try to respond as soon as possible.
