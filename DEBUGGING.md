# Debugging & Troubleshooting

This guide covers common issues encountered when using the Raspberry Pi Zero 2W sensing kit.

## 1. Connection Issues (USB/RNDIS)

If you cannot connect to the Pi via USB (`ssh pi@10.12.194.1`), check these steps for your operating system.

### Windows
**Issue:** The Pi connects but does not appear as a network adapter, or appears as "USB Serial Device".
**Fix:** You likely need to install the RNDIS driver manually.

You can install RNDIS Driver from here: [RPI USB Gadget Releases](https://github.com/raspberrypi/rpi-usb-gadget/releases)

1. Open **Device Manager**.
2. Look for "Remote NDIS Network Device" in Network Adapters.
3. Connect the device and ping `10.12.194.1` from power shell to check if it is working.


### macOS
**Issue:** "Raspberry Pi USB Gadget" shows "Not Connected" or has a self-assigned IP (169.254.x.x).
**Fix:** Enable DHCP and check connection.

1. Go to **System Settings** → **Network**.
2. Find `Raspberry Pi USB Gadget` or `USB Ethernet`.
3. Ensure "Configure IPv4" is set to **Using DHCP**.
4. If it stays yellow/orange, that is fine as long as it gets an IP (usually `10.12.194.x` but might vary). If it says self assigned IP, then try to remove the device and plug it in again after few seconds. This is a common issue with macOS, happens due to race condition between macOS and Pi's USB gadget driver.
5. Try pinging: `ping 10.12.194.1`.

### Linux
**Issue:** Interface `ens<x>` appears but no IP address.
**Fix:** Manually assign IP or use NetworkManager.

```bash
# Manual assignment
sudo ip addr add 10.12.194.2/24 dev <interface-name>
sudo ip link set <interface-name> up
ping 10.12.194.1
```

---

## 2. WiFi & Hotspot Issues

### "RPI-Zero" Hotspot Not Visible
1. **Wait**: The hotspot takes 1-2 minutes to start after boot.
2. **Reboot**: Power cycle the Pi.
3. **Check Service**: If you can SSH via USB, check the status:
   ```bash
   sudo systemctl status connect_wifi.service
   ```

### Cannot Connect to WiFi (After Setup)
If the Pi joined your WiFi but you can't find it:
1. **Find IP**: Check your router's client list for `rpi-<MAC_ADDRESS>`.
2. **mDNS**: Try `ssh pi@rpi-<MAC_ADDRESS>.local`.
3. **Fallback**: It might have failed to connect and reverted to Hotspot mode. Check if the "RPI-Zero" network is visible again.

---

## 3. Hardware Debugging

If sensors or servers are failing, perform these physical checks.

### LED Indicators
*   **Pi Zero**: Solid Green LED = Booted successfully.
*   **WhisPlay HAT**:
    *   **RGB LED**: Should be faint red by default.

### Connections
1. **HAT Seating**: Ensure the WhisPlay HAT is pressed firmly onto the Pi's GPIO header.
   *   *Warning: Only push/pull when powered OFF.*
2. **Camera Ribbon**:
   *   Verify the ribbon cable is inserted fully and straight.
   *   The **black side** of the cable usually faces the back of the board (away from the lens) on the Pi Zero end.

### Sensor Verification (I2C)
If IMU or Display fails, check I2C detection:

```bash
sudo i2cdetect -y 1
```

**Expected Output:**
*   `0x1a` : WM8960 Audio (WhisPlay)
*   **IMU Addresses**: Depending on the specific IMU used (e.g., QMI8658 is often `0x6a` or `0x6b`).
*   If the table is empty (all dashes `--`), the HAT is likely not seated correctly.

---

## 4. Server & Service Errors

If client scripts (on your PC) cannot connect:

### "Connection Refused"
The server process is likely not running on the Pi.

1. **Check Status**:
   ```bash
   # For IMU
   sudo systemctl status imu_server
   
   # For Camera
   sudo systemctl status camera_server
   
   # For Audio/Display
   sudo systemctl status audio_server
   sudo systemctl status display_server
   ```

2. **Restart Service**:
   ```bash
   sudo systemctl restart <service_name>
   ```

3. **Check Logs**:
   ```bash
   sudo journalctl -u <service_name> -n 50 --no-pager
   ```

### Audio Issues (Audio Server)
*   **Error: "amixer not mapped"**: The audio driver might not be loaded.
    *   Run: `aplay -l` to list devices.
    *   Verify `wm8960-soundcard` is listed.
    *   If missing, reinstall driver: `cd sensing/Whisplay/Driver && sudo bash install_wm8960_drive.sh`.

### Camera Issues (Camera Server)
*   **Error: "failed to import fd" or buffer errors**:
    *   Another process might be using the camera (e.g., a test script left running).
    *   Run `sudo lsof /dev/video0` to find blocking processes.
    *   Restart the camera service: `sudo systemctl restart camera_server`.


### Still Having Issues?
If the issue persists, please contact the project maintainer or open a new issue in the repository.

## Contact Details:

*   Prasoon Patidar
*   prasoonpatidar@cmu.edu
