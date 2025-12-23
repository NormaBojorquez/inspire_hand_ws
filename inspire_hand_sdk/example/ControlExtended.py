import time
import sys

from unitree_sdk2py.core.channel import ChannelPublisher, ChannelFactoryInitialize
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

# Fingers Angle
OPEN_VALUE_A = 800         # Max value 1000
CLOSE_SAFE_A = 200

THUMB_BEND_OPEN_A = 800    # Max value 1000
THUMB_BEND_CLOSED_A = 200

THUMB_ROT_OPEN_A = 800
THUMB_ROT_CLOSED_A = 200

# Position
OPEN_VALUE_P = 800
CLOSE_SAFE_P = 200

THUMB_BEND_OPEN_P = 800
THUMB_BEND_CLOSED_P = 200

THUMB_ROT_OPEN_P = 800
THUMB_ROT_CLOSED_P = 200

# Force
FORCE_VALUE = 1000          # Max value 3000 = 3kg
THUMB_BEND_FORCE = 1000
THUMB_ROT_FORCE = 1000

# Velocity
SPEED_VALUE = 1000          # Max value 1000
THUMB_BEND_SPEED = 800
THUMB_ROT_SPEED = 800

angle = 800
speed = 800
force = 200


def parse_args():

    hands = "lr"
    network = None

    if len(sys.argv) >= 2:
        hands = sys.argv[1].lower()

    if len(sys.argv) >= 3:
        network = sys.argv[2]
              
    if hands not in ("l", "r", "lr", "rl"):
        print("Valor de 'hands' inválido. Usa: l, r o lr")
        sys.exit(1)

    return hands, network


def send_command(pubs, cmd, angles, pos, force, speed):

    # cmd.pos_set = pos.copy()  # no usar por ahora
    cmd.angle_set = angles.copy()
    cmd.force_set = force.copy()  # no usar por ahora
    cmd.speed_set = speed.copy()
    cmd.mode = 0b1101  # angle + speed

    wrote_any = False
    for pub in pubs:
        if pub.Write(cmd):
            wrote_any = True

    if wrote_any:
        print(f"angles={angles}, pos={pos}, force={force}, speed={speed}")
    else:
        print("Waiting for subscriber...")


if __name__ == '__main__':

    hands, network = parse_args()

    if network:
        ChannelFactoryInitialize(0, network)
    else:
        ChannelFactoryInitialize(0)

    pubs = []

    if "r" in hands:
        pubr = ChannelPublisher("rt/inspire_hand/ctrl/r", inspire_dds.inspire_hand_ctrl)
        pubr.Init()
        pubs.append(pubr)

    if not pubs:
        print("No se seleccionó ninguna mano. Usa 'l', 'r' o 'lr'.")
        sys.exit(1)

    cmd = inspire_hand_defaut.get_inspire_hand_ctrl()

    base_angles = [
        OPEN_VALUE_A,
        OPEN_VALUE_A,
        OPEN_VALUE_A,
        OPEN_VALUE_A,
        THUMB_BEND_OPEN_A,
        THUMB_ROT_OPEN_A,
    ]

    base_positions = [
        OPEN_VALUE_P,
        OPEN_VALUE_P,
        OPEN_VALUE_P,
        OPEN_VALUE_P,
        THUMB_BEND_OPEN_P,
        THUMB_ROT_OPEN_P,
    ]

    base_force = [
        FORCE_VALUE,
        FORCE_VALUE,
        FORCE_VALUE,
        FORCE_VALUE,
        THUMB_BEND_FORCE,
        THUMB_ROT_FORCE,
    ]

    base_speed = [
        SPEED_VALUE,
        SPEED_VALUE,
        SPEED_VALUE,
        SPEED_VALUE,
        THUMB_BEND_SPEED,
        THUMB_ROT_SPEED,
    ]

    current_angles = base_angles.copy()
    current_position = base_positions.copy()
    current_force = base_force.copy()
    current_speed = base_speed.copy()

    send_command(pubs, cmd, current_angles, current_position, current_force, current_speed)

    while True:
        print(f"=== Set angle min 0 max 900 actual value = {angle} ===")
        try:
            key = input("Key> ").strip().lower()
            angle = int(key)

            if not 0 <= angle <= 900:
                print("Angle out of range. Keeping previous angle.")
        except Exception:
            print("Invalid input. Keeping previous angle.")

        print(f"=== Set Speed min 150 max 900 actual value = {speed} ===")
        try:
            key = input("Key> ").strip().lower()
            speed = int(key)

            if not 150 <= speed <= 900:
                print("Speed out of range. Keeping previous speed.")
        except Exception:
            print("Invalid input. Keeping previous speed.")

        print(f"=== Set Force min 50 max 2200 actual value {force} ===")
        try:
            key = input("Key> ").strip().lower()
            force = int(key)

            if not 50 <= force <= 3000:
                print("Force out of range. Keeping previous force.")
        except Exception:
            print("Invalid input. Keeping previous force.")

        print("=== Select Finger ===")
        print(f"Hands in use: {hands}")
        print("1: Pinky")
        print("2: Ring")
        print("3: Middle")
        print("4: Index")
        print("5: Thumb bend")
        print("6: Thumb rotation")
        print("b: Back to base pose")
        print("q: Quit\n")

        try:
            key = input("Key> ").strip().lower()

            if key == 'q':
                print("Exiting...")
                break

            if key == 'b':
                current_angles = base_angles.copy()
                print("Back to base pose.")
                send_command(pubs, cmd, current_angles, current_position, current_force, current_speed)
                continue

            if key in ['1', '2', '3', '4', '5', '6']:
                idx = int(key) - 1

                if idx in [0, 1, 2, 3]:
                    current_angles[idx] = angle
                    current_speed[idx] = speed
                    current_force[idx] = force

                elif idx == 4:
                    current_angles[4] = angle
                    current_speed[4] = speed
                    current_force[4] = force

                elif idx == 5:
                    current_angles[5] = angle
                    current_speed[5] = speed
                    current_force[5] = force

                print(f"Key {key} → {FINGER_NAMES[idx]} = {current_angles[idx]}")
                send_command(pubs, cmd, current_angles, current_position, current_force, current_speed)

            else:
                print("Invalid key. Use 1–6, b, or q.")

        except KeyboardInterrupt:
            print("Keyboard interrupt.")
            break

    # Volver a base al salir
    current_angles = base_angles.copy()
    send_command(pubs, cmd, current_angles, current_position, current_force, current_speed)
    print("Hand(s) returned to base pose.")
