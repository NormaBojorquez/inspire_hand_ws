import time
import sys
from select import select
import re
import subprocess
import threading

from evdev import InputDevice, categorize, ecodes
from unitree_sdk2py.core.channel import ChannelPublisher, ChannelFactoryInitialize
from unitree_sdk2py.utils.thread import Thread
from inspire_sdkpy import inspire_hand_defaut, inspire_dds

import numpy as np

DEV_PATH = '/dev/input/by-id/usb-SINO_WEALTH_Gaming_KB-event-kbd'

FINGER_NAMES = [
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

def send_command(pubs, cmd, angles, pos, force, speed):
    cmd.pos_set = pos.copy()
    cmd.angle_set = angles.copy()
    cmd.force_set = force.copy()
    cmd.speed_set = speed.copy()
    cmd.mode = 0b1110  # modo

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

    # Crear dispositivo y capturarlo
    dev = InputDevice(DEV_PATH)
    dev.grab()  # captura exclusiva

    pressed_keys = set()

    running = True
    last_send = 0.0
    send_interval = 0.09
    backangle = False

    try:
        while running:
            # Esperar eventos de teclado con timeout corto
            r, _, _ = select([dev.fd], [], [], 0.01)

            if r:
                for event in dev.read():
                    # Evento de LED (Caps Lock, etc)
                    #if event.type == ecodes.EV_LED:
                     #   if event.code == ecodes.LED_CAPSL:
                      #      if event.value == 1:
                       #         print("Caps Lock ACTIVADO")
                        #    else:
                         #       print("Caps Lock DESACTIVADO")
                        #continue

                    if event.type != ecodes.EV_KEY:
                        continue

                    key_event = categorize(event)
                    keycode = key_event.keycode

                    # KEY DOWN
                    if key_event.keystate == key_event.key_down:
                        pressed_keys.add(keycode)

                        # salir con ESC
                        if keycode == 'KEY_ESC':
                            print("ESC presionado, saliendo...")
                            running = False

                    # KEY UP
                    elif key_event.keystate == key_event.key_up:
                        if keycode in pressed_keys:
                            pressed_keys.remove(keycode)
                            if not 'KEY_C' in pressed_keys and backangle == False:
                                backangle = True
                            elif not 'KEY_C' in pressed_keys and backangle == True:
                                backangle = False

            if 'KEY_A' in pressed_keys:
                base_positions[0] = min(1800, base_positions[0] + 50)
            else:
                base_positions[0] = max(400, base_positions[0] - 50)
            if 'KEY_S' in pressed_keys:
                base_positions[1] = min(1800, base_positions[1] + 50)
            else:
                base_positions[1] = max(400, base_positions[1] - 50)
            if 'KEY_D' in pressed_keys:
                base_positions[2] = min(1800, base_positions[2] + 50)
            else:
                base_positions[2] = max(400, base_positions[2] - 50)
            if 'KEY_F' in pressed_keys:
                base_positions[3] = min(1800, base_positions[3] + 50)
            else:
                base_positions[3] = max(400, base_positions[3] - 50)
            if 'KEY_SPACE' in pressed_keys:
                base_positions[4] = min(1800, base_positions[4] + 100)
            else:
                base_positions[4] = max(400, base_positions[4] - 75)
                
            if 'KEY_C' in pressed_keys and backangle == False:
                base_positions[5] = min(1800, base_positions[5] + 75)
            elif 'KEY_C' in pressed_keys and backangle == True:
                base_positions[5] = max(200, base_positions[5] - 75)

            # Enviar comando cada 50 ms aprox
            now = time.time()
            if now - last_send >= send_interval:
                send_command(pubs, cmd, base_angles, base_positions, base_force, base_speed) 
                last_send = now

            time.sleep(0.01)

    finally:
        dev.ungrab()
        print("Teclado liberado")


if __name__ == "__main__":
    main()
