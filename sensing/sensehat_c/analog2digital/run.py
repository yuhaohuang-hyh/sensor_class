# from AD import ADS1015,ADS_POINTER_CONFIG
import sys
if "/home/pi/rpi-zero-setup/" not in sys.path:
    sys.path.insert(0, "/home/pi/rpi-zero-setup/")

from sensing.sensehat_c.analog2digital.AD import ADS1015,ADS_POINTER_CONFIG
import time

if __name__ == '__main__':

    print("\nADS1015 Test Program ...\r\n")
    ads1015=ADS1015()
    state=ads1015._read_u16(ADS_POINTER_CONFIG) & 0x8000
    if(state!=0x8000):
        print("\nADS1015 Error\n")
    frame_count = 0
    st_time = time.time()
    while True:
        try:
            time.sleep(0.01)
            AIN0_DATA=ads1015.ADS1015_SINGLE_READ(0)
            AIN1_DATA=ads1015.ADS1015_SINGLE_READ(1)
            AIN2_DATA=ads1015.ADS1015_SINGLE_READ(2)
            AIN3_DATA=ads1015.ADS1015_SINGLE_READ(3)
            print('\nAIN0 = %d(%.2fmv) ,AIN1 = %d(%.2fmv) ,AIN2 = %d(%.2fmv) AIN3 = %d(%.2fmv)\n\r'%(AIN0_DATA,AIN0_DATA*0.125, AIN1_DATA,AIN1_DATA*0.125,AIN2_DATA,AIN2_DATA*0.125,AIN3_DATA,AIN3_DATA*0.125))
            frame_count += 1
            if time.time() - st_time > 10:
                print(f"FPS: {frame_count / (time.time() - st_time)}")
                frame_count = 0
                st_time = time.time()
        except(KeyboardInterrupt):
            print("\n")
            break