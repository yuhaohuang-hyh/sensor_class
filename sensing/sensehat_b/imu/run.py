# from IMU import ICM20948
from sensing.sensehat_b.imu.IMU import ICM20948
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
            icm20948.icm20948MagRead()
            icm20948.icm20948CalAvgValue()
            # # time.sleep(0.1)
            icm20948.imuAHRSupdate(icm20948.MotionVal[0] * 0.0175, icm20948.MotionVal[1] * 0.0175,
                                   icm20948.MotionVal[2] * 0.0175,
                                   icm20948.MotionVal[3], icm20948.MotionVal[4], icm20948.MotionVal[5],
                                   icm20948.MotionVal[6], icm20948.MotionVal[7], icm20948.MotionVal[8])
            pitch = math.asin(-2 * icm20948.q1 * icm20948.q3 + 2 * icm20948.q0 * icm20948.q2) * 57.3
            roll = math.atan2(2 * icm20948.q2 * icm20948.q3 + 2 * icm20948.q0 * icm20948.q1,
                              -2 * icm20948.q1 * icm20948.q1 - 2 * icm20948.q2 * icm20948.q2 + 1) * 57.3
            yaw = math.atan2(-2 * icm20948.q1 * icm20948.q2 - 2 * icm20948.q0 * icm20948.q3,
                             2 * icm20948.q2 * icm20948.q2 + 2 * icm20948.q3 * icm20948.q3 - 1) * 57.3
            # print("\r\n /-------------------------------------------------------------/ \r\n")
            print('\r\n Roll = %.2f , Pitch = %.2f , Yaw = %.2f\r\n' % (roll, pitch, yaw))
            # print('\r\nAcceleration:  X = %d , Y = %d , Z = %d\r\n' % (
            # icm20948.Accel[0], icm20948.Accel[1], icm20948.Accel[2]))
            # print('\r\nGyroscope:     X = %d , Y = %d , Z = %d\r\n' % (
            # icm20948.Gyro[0], icm20948.Gyro[1], icm20948.Gyro[2]))
            # print('\r\nMagnetic:      X = %d , Y = %d , Z = %d' % ((icm20948.Mag[0]), icm20948.Mag[1], icm20948.Mag[2]))
            # print (f"Accel: {icm20948.Accel}, Gyro: {icm20948.Gyro}, Mag: {icm20948.Mag}, Roll: {roll}, Pitch: {pitch}, Yaw: {yaw}")
            frames += 1
            if time.time() - st_time > 10:
                print(f"FPS: {frames / (time.time() - st_time)}")
                frames = 0
                st_time = time.time()
        except(KeyboardInterrupt):
            print("\n")
            break
