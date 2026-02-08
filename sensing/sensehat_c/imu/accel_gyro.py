from IMU import IMU
import math

if __name__ == '__main__':
    import time
    print("\nSense HAT Test Program ...\n")
    imu = IMU()
    frame_count = 0
    st_time = time.time()
    while True:
        try:
            imu.QMI8658_Gyro_Accel_Read()
            print(f"Accel: {imu.Accel}, Gyro: {imu.Gyro}")
            time.sleep(0.01)
            frame_count += 1
            if time.time() - st_time > 10:
                print(f"FPS: {frame_count / (time.time() - st_time)}")
                frame_count = 0
                st_time = time.time()
        except(KeyboardInterrupt):
            print("\n")
            break




