import sys
from unitree_sdk2py.core.channel import ChannelPublisher, ChannelFactoryInitialize
from inspire_sdkpy import inspire_hand_defaut, inspire_dds

# Valores de apertura/cerrado
OPEN_VALUE = 800
CLOSE_VALUE = 200

# Config por mano
def create_hand_state(pub_topic):
    pub = ChannelPublisher(pub_topic, inspire_dds.inspire_hand_ctrl)
    pub.Init()

    cmd = inspire_hand_defaut.get_inspire_hand_ctrl()

    angles = [OPEN_VALUE]*6
    speed  = [200]*6
    pos    = [800]*6
    force  = [100]*6

    return {
        "pub": pub,
        "cmd": cmd,
        "angles": angles,
        "speed": speed,
        "pos": pos,
        "force": force,
    }

def send_to_hand(state, tag):
    cmd = state["cmd"]
    cmd.angle_set = state["angles"]
    cmd.speed_set = state["speed"]
    cmd.mode = 0b1001

    state["pub"].Write(cmd)
    print(f"[{tag}] → {state['angles']}")

def parse_command(cmd_string):
	
    parts = cmd_string.split("-")
    result = []

    for part in parts:
        try:
            dof_str, hand = part.split(",")
            dof = int(dof_str)
            if hand not in ("l", "r"):
                continue
            if not (0 <= dof <= 5):
                continue
            result.append((hand, dof))
        except:
            pass

    return result


# ------------------------------------------
if __name__ == "__main__":

    ChannelFactoryInitialize(0)

    # Crear estados de ambas manos
    hands = {}
    hands["l"] = create_hand_state("rt/inspire_hand/ctrl/l")
    hands["r"] = create_hand_state("rt/inspire_hand/ctrl/r")

    print("\nControl por comandos:")
    print("Ejemplo:   4,l-1,r")

    try:
        while True:
            cmd_str = input("cmd> ").strip()

            if cmd_str == "q":
                break

            commands = parse_command(cmd_str)
            if not commands:
                print("Comando inválido.")
                continue

            for (hand, dof) in commands:
                state = hands[hand]

                # Toggle simple entre abierto/cerrado
                current = state["angles"][dof]
                state["angles"][dof] = CLOSE_VALUE if current == OPEN_VALUE else OPEN_VALUE

            # Enviar por DDS a cada mano involucrada
            for side in ("l", "r"):
                send_to_hand(hands[side], side)

    except KeyboardInterrupt:
        pass

    print("Exit.")
