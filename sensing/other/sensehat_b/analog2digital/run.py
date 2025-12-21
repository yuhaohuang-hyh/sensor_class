from AD import SGM58031,SGM_POINTER_CONFIG
from sensing.sensehat_b.analog2digital.AD import SGM58031,SGM_POINTER_CONFIG
import time

if __name__ == '__main__':

    print("\nSGM58031 Test Program ...\r\n")
    sgm58031=SGM58031()
    state=sgm58031._read_u16(SGM_POINTER_CONFIG) & 0x8000
    if(state!=0x8000):
        print("\nSGM58031 Error\n")
    while True:
        try:
            time.sleep(0.5)
            AIN0_DATA=sgm58031.SGM58031_SINGLE_READ(0)
            AIN1_DATA=sgm58031.SGM58031_SINGLE_READ(1)
            AIN2_DATA=sgm58031.SGM58031_SINGLE_READ(2)
            AIN3_DATA=sgm58031.SGM58031_SINGLE_READ(3)
            print('\nAIN0 = %d(%.2fmv) ,AIN1 = %d(%.2fmv) ,AIN2 = %d(%.2fmv) AIN3 = %d(%.2fmv)\n\r'%(AIN0_DATA,AIN0_DATA*0.125, AIN1_DATA,AIN1_DATA*0.125,AIN2_DATA,AIN2_DATA*0.125,AIN3_DATA,AIN3_DATA*0.125))
        except(KeyboardInterrupt):
            print("\n")
            break