from IMU import ICM20948
import math

if __name__ == '__main__':
    import time

    print("\nSense HAT Test Program ...\n")

    icm20948 = ICM20948()
    frames = 0
    st_time = time.time()
    while True:
        try:
            icm20948.icm20948_Gyro_Accel_Read()
            print(f"Accel: {icm20948.Accel}, Gyro: {icm20948.Gyro}")
            frames += 1
            if time.time() - st_time > 10:
                print(f"FPS: {frames / (time.time() - st_time)}")
                frames = 0
                st_time = time.time()
        except(KeyboardInterrupt):
            print("\n")
            break
