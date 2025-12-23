from pymodbus.client import ModbusTcpClient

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
THUMB_BEND_POS_H = 1493

THUMB_ROT_POS_L = 1494
THUMB_ROT_POS_H = 1495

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

class DexterousHandModbus: #connection via modbus
    def __init__(self, host="192.168.123.211", port=6000, unit=1):
        self.client = ModbusTcpClient(host=host, port=port)
        self.unit = unit

    def connect(self):
        if not self.client.connect():
            raise RuntimeError("Could not connect to dexterous hand via Modbus TCP")

    def close(self):
        self.client.close()

    # ------------- Helpers -------------

    def _finger_index(self, finger_name: str) -> int:
        if finger_name not in FINGER_TO_INDEX:
            raise ValueError(f"Unknown finger name: {finger_name}")
        return FINGER_TO_INDEX[finger_name]

    def _write_reg(self, address: int, value: int):
        """
        Escribe un solo registro holding (FC=6).
        """
        rr = self.client.write_register(address=address, value=value, unit=self.unit)
        if rr.isError():
            raise RuntimeError(f"Modbus write error at address {address}: {rr}")

    def _read_reg(self, address: int) -> int:
        """
        Lee un solo registro holding (FC=3).
        """
        rr = self.client.read_holding_registers(address=address, count=1, unit=self.unit)
        if rr.isError():
            raise RuntimeError(f"Modbus read error at address {address}: {rr}")
        return rr.registers[0]

    # ------------- ANGLE_SET(m) -------------

    def set_finger_angle(self, finger_name: str, angle: int):
        """
        Escribe ANGLE_SET(m) para un dedo específico.
        angle en [0..1000], o -1 para 'no action' según manual.
        """
        idx = self._finger_index(finger_name)

        if angle != -1:
            angle = max(ANGLE_MIN, min(ANGLE_MAX, angle))

        addr = ANGLE_SET_BASE + idx
        self._write_reg(addr, angle)
        print(f"[ANGLE_SET] {finger_name} (DOF{idx}) @ reg {addr} = {angle}")

    def get_finger_angle_set(self, finger_name: str) -> int:
        """
        Lee el valor actual de ANGLE_SET(m) desde el registro.
        (ojo: no es ANGLE_ACT, es lo que está en el setpoint).
        """
        idx = self._finger_index(finger_name)
        addr = ANGLE_SET_BASE + idx
        val = self._read_reg(addr)
        print(f"[ANGLE_SET] read {finger_name} (DOF{idx}) @ reg {addr} = {val}")
        return val

    # ------------- POS_SET(m) -------------

    def set_finger_pos(self, finger_name: str, pos: int):
        """
        Escribe POS_SET(m) (posición de actuador) para un dedo específico.
        Rango 0-2000 según manual.
        0   = actuador al mínimo recorrido (dedo muy abierto)
        2000= actuador al máximo recorrido (dedo muy flexionado)
        -1  = sin acción (no recomendado para setear ángulos).
        """
        idx = self._finger_index(finger_name)

        if pos != -1:
            pos = max(POS_MIN, min(POS_MAX, pos))

        addr = POS_SET_BASE + idx
        self._write_reg(addr, pos)
        print(f"[POS_SET] {finger_name} (DOF{idx}) @ reg {addr} = {pos}")

    def get_finger_pos_set(self, finger_name: str) -> int:
        """
        Lee el valor actual de POS_SET(m) (setpoint de actuador).
        (distinto de POS_ACT, que son registros de sólo lectura).
        """
        idx = self._finger_index(finger_name)
        addr = POS_SET_BASE + idx
        val = self._read_reg(addr)
        print(f"[POS_SET] read {finger_name} (DOF{idx}) @ reg {addr} = {val}")
        return val

if __name__ == "__main__":
    hand = DexterousHandModbus(host="192.168.123.211", port=6000, unit=1)
    hand.connect()

    try:
        # Ejemplos de uso:

        # 1) Cerrar un poco el índice por ángulo:
        hand.set_finger_angle("index", 800)

        # 4) Leer qué quedó seteado:
        hand.get_finger_angle_set("index")

    finally:
        hand.close()
