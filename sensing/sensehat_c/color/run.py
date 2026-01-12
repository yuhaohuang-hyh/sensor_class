#!/usr/bin/python
# -*- coding: UTF-8 -*-
from __future__ import print_function
import sys
if "/home/pi/rpi-zero-setup/" not in sys.path:
    sys.path.insert(0, "/home/pi/rpi-zero-setup/")

import time
# from TCS34087 import TCS34087
from sensing.sensehat_c.color.TCS34087 import TCS34087

try:
    Light=TCS34087(0X29, debug=False)
    if(Light.TCS34087_init() == 1):
        print("TCS34087 initialization error!!")
    else:
        print("TCS34087 initialization success!!")
    time.sleep(2)
    frame_count = 0
    st_time = time.time()
    while True:
        Light.Get_RGBData()
        Light.GetRGB888()
        Light.GetRGB565()
        print("R: %d "%Light.RGB888_R, end = "")
        print("G: %d "%Light.RGB888_G, end = "")
        print("B: %d "%Light.RGB888_B, end = "")
        print("C: %#x "%Light.C, end = "")
        print("RGB565: %#x "%Light.RG565, end ="")
        print("RGB888: %#x "%Light.RGB888, end = "")
        print("LUX: %d "%Light.Get_Lux(), end = "")
        print("CT: %dK "%Light.Get_ColorTemp(), end ="")
        print("INT: %d "%Light.GetLux_Interrupt())
        frame_count += 1
        if time.time() - st_time > 10:
            print(f"FPS: {frame_count / (time.time() - st_time)}")
            frame_count = 0
            st_time = time.time()

except:
    print ("\nProgram end")
    exit()
