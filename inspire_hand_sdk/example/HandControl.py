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

class DexterousHandModbus:
    def __init__(self, host="192.168.123.211", port=6000, unit=1):
        self.client = ModbusTcpClient(host=host, port=port)
        self.unit = unit

    def connect(self):
        if not self.client.connect():
            raise RuntimeError("Could not connect to dexterous hand via Modbus TCP")

    def close(self):
        self.client.close()

    def write_reg(self, address: int, value: int):
        rr = self.client.write_register(address=address, value=value, unit=self.unit)
        if rr.isError():
            raise RuntimeError(f"Modbus write error at address {address}: {rr}")

    def read_reg(self, address: int) -> int:
        rr = self.client.read_holding_registers(address=address, count=1, unit=self.unit)
        if rr.isError():
            raise RuntimeError(f"Modbus read error at address {address}: {rr}")
        return rr.registers[0]

    # --- Helpers de “tipo” (siguen siendo low-level) ---

    def write_angle(self, address: int, angle: int):
        if angle != -1:
            angle = max(ANGLE_MIN, min(ANGLE_MAX, angle))
        self.write_reg(address, angle)

    def write_pos(self, address: int, pos: int):
        if pos != -1:
            pos = max(POS_MIN, min(POS_MAX, pos))
        self.write_reg(address, pos)

if __name__ == "__main__":
    hand = DexterousHandModbus()
    hand.connect()
    try:

        hand.write_angle(PINKY_ANG_L, 200)
        hand.write_angle(RING_ANG_L, 200)
        hand.write_angle(MIDDLE_ANG_L, 200)
        hand.write_angle(INDEX_ANG_L, 200)
        hand.write_angle(THUMB_BEND_ANG_L, 200)
        hand.write_angle(THUMB_ROT_ANG_L,800)

        val = hand.read_reg(MIDDLE_ANG_L)
        print("MIDDLE_ANG_L =", val)
    finally:
        hand.close()
