import time
import sys

from unitree_sdk2py.core.channel import ChannelPublisher, ChannelFactoryInitialize
from unitree_sdk2py.core.channel import ChannelSubscriber, ChannelFactoryInitialize
from unitree_sdk2py.utils.thread import Thread

from inspire_sdkpy import inspire_hand_defaut, inspire_dds
import numpy as np

# Mapping DOFs for RH56DFTP
FINGER_NAMES = [
    "Pinky finger (DOF0)",
    "Ring finger (DOF1)",
    "Middle finger (DOF2)",
    "Index finger (DOF3)",
    "Thumb bending (DOF4)",
    "Thumb rotation (DOF5)",
]

# 0   -> fist closed
# 1000 -> hand fully open
OPEN_VALUE   = 800       # fully open 100. but for security only open to 800
CLOSE_SAFE   = 200       # closed, but not fully to avoid hard collision

# For thumb we can use slightly different values
THUMB_BEND_OPEN   = 800
THUMB_BEND_CLOSED = 200   # more flexion but not full 0

THUMB_ROT_OPEN    = 200   # neutral-ish rotation
THUMB_ROT_CLOSED  = 800   # more opposition

def send_command(publ, pubr, cmd, angles):
    """
    Send command to both hands with the given angles.
    """
    cmd.angle_set = angles.copy()
    cmd.mode = 0b0001  # angle control mode
    if publ.Write(cmd) and pubr.Write(cmd):
        print(f"Sent angles: {angles}")
    else:
        print("Waiting for subscriber...")

if __name__ == '__main__':

    # DDS init
    if len(sys.argv) > 1:
        ChannelFactoryInitialize(0, sys.argv[1])
    else:
        ChannelFactoryInitialize(0)

    # Publishers: right & left hand
    pubr = ChannelPublisher("rt/inspire_hand/ctrl/r", inspire_dds.inspire_hand_ctrl)
    pubr.Init()
    
    publ = ChannelPublisher("rt/inspire_hand/ctrl/l", inspire_dds.inspire_hand_ctrl)
    publ.Init()

    # Command object
    cmd = inspire_hand_defaut.get_inspire_hand_ctrl()

    # Base pose: hand open
    base_angles = [
        OPEN_VALUE,        # DOF0: pinky
        OPEN_VALUE,        # DOF1: ring
        OPEN_VALUE,        # DOF2: middle
        OPEN_VALUE,        # DOF3: index
        THUMB_BEND_OPEN,   # DOF4: thumb bend
        THUMB_ROT_OPEN,    # DOF5: thumb rotation
    ]

    # Current pose
    current_angles = base_angles.copy()

    # Send base pose (hand open)
    send_command(publ, pubr, cmd, current_angles)

    print("=== Inspire Hand keyboard control (0 = closed, 1000 = open) ===")
    print(f"1: Pinky finger (DOF0)   → toggle {OPEN_VALUE} / {CLOSE_SAFE}")
    print(f"2: Ring finger (DOF1)     → toggle {OPEN_VALUE} / {CLOSE_SAFE}")
    print(f"3: Middle finger (DOF2)   → toggle {OPEN_VALUE} / {CLOSE_SAFE}")
    print(f"4: Index finger (DOF3)    → toggle {OPEN_VALUE} / {CLOSE_SAFE}")
    print(f"5: Thumb bending (DOF4)   → toggle {THUMB_BEND_OPEN} / {THUMB_BEND_CLOSED}")
    print(f"6: Thumb rotation (DOF5)  → toggle {THUMB_ROT_OPEN} / {THUMB_ROT_CLOSED}")
    print("b: Back to base pose (all open)")
    print("q: Quit")
    print("\nType a key (1–6, b, q) and press Enter.\n")

    try:
        while True:
            key = input("Key> ").strip().lower()

            if key == 'q':
                print("Exiting...")
                break

            if key == 'b':
                current_angles = base_angles.copy()
                print("Back to base (hand open).")
                send_command(publ, pubr, cmd, current_angles)
                continue

            if key in ['1', '2', '3', '4', '5', '6']:
                idx = int(key) - 1  # 1→0, ..., 6→5

                # DOF0–3: fingers, toggle OPEN ↔ CLOSE_SAFE
                if idx in [0, 1, 2, 3]:
                    if current_angles[idx] == OPEN_VALUE:
                        current_angles[idx] = CLOSE_SAFE
                    else:
                        current_angles[idx] = OPEN_VALUE

                # DOF4: thumb bending
                elif idx == 4:
                    if current_angles[4] == THUMB_BEND_OPEN:
                        current_angles[4] = THUMB_BEND_CLOSED
                    else:
                        current_angles[4] = THUMB_BEND_OPEN

                # DOF5: thumb rotation
                elif idx == 5:
                    if current_angles[5] == THUMB_ROT_OPEN:
                        current_angles[5] = THUMB_ROT_CLOSED
                    else:
                        current_angles[5] = THUMB_ROT_OPEN

                print(f"Key {key} = {FINGER_NAMES[idx]} to angle: {current_angles[idx]}")
                send_command(publ, pubr, cmd, current_angles)
            else:
                print("Invalid key. Use 1–6, b or q")

    except KeyboardInterrupt:
        print("Interrupted by user (Ctrl+C).")

    # On exit: go back to hand open
    current_angles = base_angles.copy()
    send_command(publ, pubr, cmd, current_angles)
    print("Hand returned to open pose.")
