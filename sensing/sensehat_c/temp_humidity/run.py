import time
import sys
if "/home/pi/rpi-zero-setup/" not in sys.path:
    sys.path.insert(0, "/home/pi/rpi-zero-setup/")

import lgpio as sbc
# from SHTC3 import SHTC3, SHTC3_I2C_ADDRESS
from sensing.sensehat_c.temp_humidity.SHTC3 import SHTC3, SHTC3_I2C_ADDRESS

if __name__ == "__main__":
    try:
        shtc3 = SHTC3(sbc, 1, SHTC3_I2C_ADDRESS)

        while True:
            print("Temperature = %6.2f°C , Humidity = %6.2f%%" % (shtc3.SHTC3_Read_TH(), shtc3.SHTC3_Read_RH()))
    except:
        print("\nProgram end")
        exit()