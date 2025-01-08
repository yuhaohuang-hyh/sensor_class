#!/bin/bash

# Function to set the hostname
set_hostname() {
    read -p "Enter the new hostname: " new_hostname
    if [ -z "$new_hostname" ]; then
        echo "Hostname cannot be empty, Rerun the script and enter a valid hostname."
        exit 1
    fi
    sudo hostnamectl set-hostname "$new_hostname"
    echo "Hostname set to $new_hostname"

    # Update /etc/hosts
    sudo sed -i "s/127.0.1.1.*/127.0.1.1 $new_hostname/g" /etc/hosts
    echo "127.0.1.1 $new_hostname" | sudo tee -a /etc/hosts
}

# Function to change the password
change_password() {
    echo "Changing password for user pi"
    sudo passwd pi
}

# Main script execution
echo "Starting 17722 setup script..."

# Set hostname -- To be enabled later
# set_hostname

# Change password
change_password

echo "Setup complete. Relogin to see the changes."
# give instructions for login here
echo "After reboot, login with: ssh pi@"$(hostname)" and the new password."
