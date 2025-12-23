import time
import sys
from select import select
import re
import subprocess
import threading
import json

from evdev import InputDevice, categorize, ecodes
from unitree_sdk2py.core.channel import ChannelPublisher, ChannelFactoryInitialize
from unitree_sdk2py.utils.thread import Thread
from inspire_sdkpy import inspire_hand_defaut, inspire_dds

import numpy as np

DEV_PATH = '/dev/input/by-id/usb-SINO_WEALTH_Gaming_KB-event-kbd'

FINGER_NAMES = [ #no se usa
    "Pinky finger (DOF0)",
    "Ring finger (DOF1)",
    "Middle finger (DOF2)",
    "Index finger (DOF3)",
    "Thumb bending (DOF4)",
    "Thumb rotation (DOF5)",
]

VALUE_A = 850 				# Max value = 1000, 0 Open hand
THUMB_BEND_A = 850
THUMB_ROT_A = 850

VALUE_P = 400 				# Max value = 2000, 0 Close hand
THUMB_BEND_P = 400
THUMB_ROT_P = 400

FORCE_VALUE = 400          # Max value 3000 = 3kg
THUMB_BEND_FORCE = 400
THUMB_ROT_FORCE = 400

SPEED_VALUE = 500          # Max value 1000 = 600ms, 600 = 1000ms/1s
THUMB_BEND_SPEED = 500
THUMB_ROT_SPEED = 500

def parse_args():
    hands = "r"
    network = None

    if len(sys.argv) >= 2:
        hands = sys.argv[1].lower()

    if len(sys.argv) >= 3:
        network = sys.argv[2]

    if hands not in ("l", "r", "lr", "rl"):
        print("Valor de 'hands' inválido. Usa: l, r o lr")
        sys.exit(1)

    return hands, network

angle_act_state = {"values": None}
angle_lock = threading.Lock()

def extraer_angle_act(line: str):
	
    m = re.search(r"'ANGLE_ACT': \(([^)]*)\)", line)
    if not m:
        return None

    nums = m.group(1)
    try:
        return [int(x.strip()) for x in nums.split(",")]
    except ValueError:
        return None

def launch_reader_process():
    proc = subprocess.Popen(
        ["python", "reader_hand.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    def _reader_loop():
        try:
            for line in proc.stdout:
                line = line.strip()
                if not line:
                    continue

                angle_act = extraer_angle_act(line)
                if angle_act is not None:
                    with angle_lock:
                        angle_act_state["values"] = angle_act
        finally:
            proc.terminate()

    t = threading.Thread(target=_reader_loop, daemon=True)
    t.start()

def send_command(pubs, cmd, angles, pos, force, speed, mode):
    cmd.pos_set = pos.copy()
    cmd.angle_set = angles.copy()
    cmd.force_set = force.copy()
    cmd.speed_set = speed.copy()
    cmd.mode = mode  # modo

    wrote_any = False
    for pub in pubs:
        if pub.Write(cmd):
            wrote_any = True

    if wrote_any:
        print(f"angles={angles}, pos={pos}, force={force}, speed={speed}")
    else:
        print("Waiting for subscriber...")


def main():
    hands, network = parse_args()

    if network:
        ChannelFactoryInitialize(0)
    else:
        ChannelFactoryInitialize(0, network)

    pubs = []

    if "r" in hands:
        pubr = ChannelPublisher(f"rt/inspire_hand/ctrl/r", inspire_dds.inspire_hand_ctrl)
        pubr.Init()
        pubs.append(pubr)

    if not pubs:
        print("No se seleccionó ninguna mano. Usa 'l', 'r' o 'lr'.")
        sys.exit(1)

    cmd = inspire_hand_defaut.get_inspire_hand_ctrl()

    base_angles = [
        VALUE_A,
        VALUE_A,
        VALUE_A,
        VALUE_A,
        THUMB_BEND_A,
        THUMB_ROT_A,
    ]

    base_positions = [
        VALUE_P,
        VALUE_P,
        VALUE_P,
        VALUE_P,
        THUMB_BEND_P,
        THUMB_ROT_P,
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

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            data = json.loads(line)
        except Exception as e:
            print("JSON inválido:", e, flush=True)
            continue

        if "hands" not in data or not isinstance(data["hands"], list):
            print("Json incompleto", flush=True)
            continue

        mode = 0
        angles = base_angles.copy()
        positions = base_positions.copy()
        force = base_force.copy()
        speed = base_speed.copy()

        for hand in data["hands"]:
            if hand.get("hand") != "r":
                continue

            for finger in hand.get("fingers", []):
                fid = finger.get("finger")
                if fid is None or not 0 <= fid < 6:
                    continue

                mode = finger.get("mode", mode or 0)
                angles[fid]    = int(finger.get("angle", angles[fid]))
                positions[fid] = int(finger.get("position", positions[fid]))
                force[fid]     = int(finger.get("force", force[fid]))
                speed[fid]     = int(finger.get("speed", speed[fid]))

        if mode is None:
            print("[R] No llegó comando para mano r en este frame", flush=True)
            continue

        print("[R] subproceso", flush=True)
        send_command(pubs, cmd, angles, positions, force, speed, mode)


if __name__ == "__main__":
    main()
