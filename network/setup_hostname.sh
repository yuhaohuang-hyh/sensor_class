#!/bin/bash

# ----  Update to unique hostname based on MAC address of wlan0  ----

#change network hostname based on mac address of wlan0
MAC_ADDRESS=$(ifconfig wlan0 | grep "ether " | awk '{print $2}')
# replace : with - in MAC_ADDRESS, and add rpi- prefix
HOSTNAME="rpi-$(echo $MAC_ADDRESS | sed 's/://g')"

# check if hostname is already set
CURRENT_HOSTNAME=$(hostname)
if [ "$CURRENT_HOSTNAME" == "$HOSTNAME" ]; then
  echo "Hostname already set to $HOSTNAME"
  exit 0
else
  echo "Hostname not set to $HOSTNAME"

  # change hostname
  echo "Changing hostname to $HOSTNAME"
  hostnamectl set-hostname $HOSTNAME

  # update /etc/hosts
  sed -i "s/raspberrypi/$HOSTNAME/g" /etc/hosts
  sleep 2
  # verify hostname change
  echo "Hostname changed to $(hostname)"

  # ----  End of hostname update  ----
  # reboot to apply changes
  echo "Rebooting..."
  reboot
fi