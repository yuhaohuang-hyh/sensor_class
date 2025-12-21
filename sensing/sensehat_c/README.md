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


## Step 3: install lgpio for cpp based IMU (used for default server)

### 3a. Install the lgpio library 

```bash
sudo su
wget https://github.com/joan2937/lg/archive/master.zip
unzip master.zip
cd lg-master
sudo make install 
# For more information, please refer to the official website: https://github.com/gpiozero/lg
```


### 3b. Test by compiling and running the lgpio example code

```bash
$ cd imu/lgpio
$ sudo make
$ sudo ./main # should print the same thing as python run.
```

