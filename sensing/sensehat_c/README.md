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


## Step 3: Install supporting python packages

```

```

