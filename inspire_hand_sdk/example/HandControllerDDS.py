import time
import sys

from unitree_sdk2py.core.channel import ChannelPublisher, ChannelFactoryInitialize
from unitree_sdk2py.core.channel import ChannelSubscriber, ChannelFactoryInitialize
from unitree_sdk2py.utils.thread import Thread

from inspire_sdkpy import inspire_hand_defaut, inspire_dds
import numpy as np

#Def Finger Speed Address
PINKY_SPE_L = 1032
PINKY_SPE_H = 1033

RING_SPE_L = 1034
RING_SPE_H = 1035

MIDDLE_SPE_L = 1036
MIDDLE_SPE_H = 1037

INDEX_SPE_L = 1038
INDEX_SPE_H = 1039

THUMB_BEND_SPE_L = 1040
THUMB_BEND_SPE_H = 1041

THUMB_ROT_SPE_L = 1042
THUMB_ROT_SPE_H = 1043

#Def Finger Force Address
PINKY_FOR_L = 1044
PINKY_FOR_H = 1045

RING_FOR_L = 1046
RING_FOR_H = 1047

MIDDLE_FOR_L = 1048
MIDDLE_FOR_H = 1049

INDEX_FOR_L = 1050
INDEX_FOR_H = 1051

THUMB_BEND_FOR_L = 1052
THUMB_BEND_FOR_H = 1053

THUMB_ROT_FOR_L = 1054
THUMB_ROT_FOR_H = 1055

#Def Finger Position Address
PINKY_POS_L = 1474
PINKY_POS_H = 1475

RING_POS_L = 1476
RING_POS_H = 1477

MIDDLE_POS_L = 1478
MIDDLE_POS_H = 1479

INDEX_POS_L = 1480
INDEX_POS_H = 1481

THUMB_BEND_POS_L = 1482
THUMB_BEND_POS_H = 1483

THUMB_ROT_POS_L = 1484
THUMB_ROT_POS_H = 1485

#Def Finger Angle Address
PINKY_ANG_L = 1486
PINKY_ANG_H = 1487

RING_ANG_L = 1488
RING_ANG_H = 1489

MIDDLE_ANG_L = 1490
MIDDLE_ANG_H = 1491

INDEX_ANG_L = 1492
INDEX_ANG_H = 1493

THUMB_BEND_ANG_L = 1494
THUMB_BEND_ANG_H = 1495

THUMB_ROT_ANG_L = 1496
THUMB_ROT_ANG_H = 1497

SPE_MIN = 200
SPE_MAX = 1000 # 600ms

FOR_MIN = 0
FOR_MAX = 2800 #2kg and 800g

POS_MIN = 0
POS_MAX = 1800 # the real max value is 2000 but for not force the motor i set as 1800

ANGLE_MIN = 0
ANGLE_MAX = 800 # same case as position max value is 1000 but i set max as 800

def send_command(publ, pubr, cmd, angles, pos, force, speed):
    #cmd.pos_set = pos.copy() do not use
    cmd.angle_set = angles.copy()
    #cmd.force_set = force.copy() do not use for now
    cmd.speed_set = speed.copy()
    cmd.mode = 0b0001  # angle
    if publ.Write(cmd) and pubr.Write(cmd):
        print(f"angles={angles}, pos={pos}, force={force}, speed={speed}")
    else:
        print("Waiting for subscriber...")

if __name__ == "__main__":
	
	if len(sys.argv) > 1:
		ChannelFactoryInitialize(0, sys.argv[1])
    else:
		ChannelFactoryInitialize(0)

    pubr = ChannelPublisher("rt/inspire_hand/ctrl/r", inspire_dds.inspire_hand_ctrl)
    pubr.Init()

    publ = ChannelPublisher("rt/inspire_hand/ctrl/l", inspire_dds.inspire_hand_ctrl)
    publ.Init()
    
    cmd = inspire_hand_defaut.get_inspire_hand_ctrl()

    try:
		current_angles

        send_command(publ, pubr, cmd, current_angles, current_position, current_force, current_speed)

        val = hand.read_reg(MIDDLE_ANG_L)
        
    finally:
        hand.close()
