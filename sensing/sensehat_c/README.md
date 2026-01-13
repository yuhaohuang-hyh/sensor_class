> **[← Back to Main README](../../README.md)**

# Setup Instructions for Sensehat C.

For full setup instructions, please refer to the relevant sections of [clean_install_64bit.md](../../clean_install_64bit.md). Follow the steps there before we setup SenseHat C installation and configuration on your Raspberry Pi.

## Step 1: Setup python environment

https://docs.astral.sh/uv/getting-started/installation/

```bash
$ curl -LsSf https://astral.sh/uv/install.sh | sh # Install uv
$ uv venv --system-site-packages --python 3.13.5 .venv # create virtual environment with allowing system packages
$ source .venv/bin/activate #activate virtual env
$ uv sync # sync with the packages
$ sudo apt install python3-pip python3-spidev python3-smbus -y # install supporting system packages
```

## Step 2: Enable I2C Interface

Before using the SenseHAT C, you need to enable the I2C interface on your Raspberry Pi.

1. Open the Pi configuration tool:
   ```bash
   sudo raspi-config
   ```

2. Use the arrow keys and navigate to:  
   `Interface Options` → `I2C` → Enable

3. Select `<Finish>` and reboot if prompted.

4. After reboot, verify that I2C is enabled by running:
   ```bash
   ls /dev/i2c-*
   ```

You should see output like `/dev/i2c-1` if the I2C interface is enabled successfully.


## Step 3: Running Sensing Modules

To run any of the sensing modules, navigate to the respective folder and run the `run.py` file:

```bash
# For temperature and humidity sensor
cd temp_humidity
python run.py

# For pressure sensor (also include temperature values)
cd pressure
python run.py

# For IMU (accelerometer, gyroscope and magnetometer)
cd imu
python run.py

# For color sensor
cd color
python run.py

# For analog-to-digital converter pins AIN0 to AIN3
cd analog2digital
python run.py
```

Each module can be run independently by navigating to its folder and executing `python run.py`.


## Step 4: install lgpio for cpp based IMU (used for default server)

### 4a. Install the lgpio library 

```bash
sudo su
wget https://github.com/joan2937/lg/archive/master.zip
unzip master.zip
cd lg-master
sudo make install 
# For more information, please refer to the official website: https://github.com/gpiozero/lg
```


### 4b. Test by compiling and running the lgpio example code

```bash
$ cd imu/lgpio
$ sudo make
$ sudo ./main # should print the same thing as python run.
```

### 4c. Build the IMU TCP Server

```bash
$ cd imu/lgpio
$ sudo make imu_server
```

### 4d. Test the IMU Server manually (optional)

```bash
$ sudo ./imu_server
# In another terminal, connect with:
# nc localhost 8765
# Then type: START
# You should see JSON data streaming
# Type: STOP to stop streaming
# Type: DISCONNECT to close connection
```

## Step 5: Setup IMU Server as a System Service

To have the IMU server start automatically on boot:

### 5a. Update the service file paths (if needed)

Edit `imu/lgpio/server/imu_server.service` and verify the paths match your installation:
```bash
WorkingDirectory=/home/pi/rpi-zero-setup/sensing/sensehat_c/imu/lgpio
ExecStart=/home/pi/rpi-zero-setup/sensing/sensehat_c/imu/lgpio/imu_server 8765
```

If you installed the repo in a different location, update these paths accordingly.

### 5b. Install and enable the service

```bash
# Copy the service file to systemd directory
sudo cp imu/lgpio/server/imu_server.service /etc/systemd/system/

# Reload systemd to recognize the new service
sudo systemctl daemon-reload

# Enable the service to start on boot
sudo systemctl enable imu_server.service

# Start the service immediately
sudo systemctl start imu_server.service

# Check service status
sudo systemctl status imu_server.service
```

### 5c. Useful service management commands

```bash
# Stop the service
sudo systemctl stop imu_server.service

# Restart the service
sudo systemctl restart imu_server.service

# Disable auto-start on boot
sudo systemctl disable imu_server.service

# View service logs
sudo journalctl -u imu_server.service -f

# View recent logs
sudo journalctl -u imu_server.service -n 50
```

### 5d. Testing the service

Once the service is running, you can connect to it from any machine on the network:

```bash
# From the Raspberry Pi
nc localhost 8765

# From another machine (replace with Pi's IP address)
nc 192.168.1.100 8765

# Then type commands:
START     # Begin streaming IMU data
STOP      # Stop streaming
DISCONNECT # Close connection
```

### 5e. Troubleshooting the service

If the service fails to start:

```bash
# Check service status and errors
sudo systemctl status imu_server.service

# View detailed logs
sudo journalctl -u imu_server.service -n 50

# Check if I2C is working
ls /dev/i2c-*
sudo i2cdetect -y 1

# Try running manually to see errors
cd ~/rpi-zero-setup/sensing/sensehat_c/imu/lgpio
sudo ./imu_server

# If it works manually but not as service, the issue might be timing
# The service waits 2 seconds for I2C to be ready, but you may need more
# Edit the service file and increase the sleep time:
sudo nano /etc/systemd/system/imu_server.service
# Change: ExecStartPre=/bin/sleep 2
# To:     ExecStartPre=/bin/sleep 5

# Then reload and restart:
sudo systemctl daemon-reload
sudo systemctl restart imu_server.service
```

