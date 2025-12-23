import asyncio
import json
import time
import websockets
from inspire_sdkpy import inspire_sdk

#WS_HOST_URI = "ws://192.168.123.234:8080"
WS_HOST_URI = "ws://192.168.123.213:8080"
HAND_IP = "192.168.123.211"
DEVICE_ID = 0
LR = "r"

READ_HZ = 200
SEND_HZ = 30
RETRY_SEC = 1.0

latest = {"angle_act": None, "force_act": None, "pos_act": None, "current": None, "error": None, "status": None, "temp": None}
t = {"touch": None}

async def read_hand_loop():
    handler = inspire_sdk.ModbusDataHandler(ip=HAND_IP, LR=LR, device_id=DEVICE_ID)
    await asyncio.sleep(0.5)

    loop = asyncio.get_running_loop()
    dt = 1.0 / max(1.0, float(READ_HZ))

    while True:
        data_dict = await loop.run_in_executor(None, handler.read)
        states = data_dict.get("states", {})
        latest["angle_act"] = list(states.get("ANGLE_ACT", []))
        latest["force_act"] = list(states.get("FORCE_ACT", []))
        latest["pos_act"]   = list(states.get("POS_ACT", []))
        latest["current"]   = list(states.get("CURRENT", []))
        latest["error"]     = list(states.get("ERROR", []))
        latest["status"]    = list(states.get("STATUS", []))
        latest["temp"]      = list(states.get("TEMP", []))

        touch = data_dict.get("touch", {})
        t["touch"]          = list(touch.get("touch", {}))
        await asyncio.sleep(dt)
        

async def ws_sender(ws):
    while True:
        if latest["angle_act"] is not None:
            await ws.send(json.dumps({
                "type": "state",
                "angle_act": latest["angle_act"],
                "force_act": latest["force_act"],
                "pos_act": latest["pos_act"],
                "current": latest["current"],
                "error": latest["error"],
                "status": latest["status"],
                "temp": latest["temp"],
            }))
        await asyncio.sleep(1.0)

async def ws_receiver(ws):
    async for msg in ws:
        try:
            data = json.loads(msg)
        except json.JSONDecodeError:
            print("[CLIENT] MSG (no JSON):", msg)
            continue

        t = data.get("type")
        if t == "ack":
            # print("[CLIENT] ACK:", data)
            pass
        elif t == "cmd":
            #host manda un comando para actuar localmente
            print("[CLIENT] CMD:", data)
        elif t == "error":
            print("[CLIENT] ERROR:", data.get("msg"))
        else:
            print("[CLIENT] RX:", data)

async def connect_loop():
    while True:
        try:
            async with websockets.connect(WS_HOST_URI, ping_interval=20, ping_timeout=20) as ws:
                print("[CLIENT] Conectado a", WS_HOST_URI)

                send_task = asyncio.create_task(ws_sender(ws))
                recv_task = asyncio.create_task(ws_receiver(ws))

                done, pending = await asyncio.wait(
                    {send_task, recv_task},
                    return_when=asyncio.FIRST_EXCEPTION
                )

                # si una falla, cancela la otra
                for p in pending:
                    p.cancel()

        except Exception as e:
            print("[CLIENT] WS desconectado / error:", repr(e))
            await asyncio.sleep(RETRY_SEC)

async def main():
    asyncio.create_task(read_hand_loop())
    await connect_loop()

if __name__ == "__main__":
    asyncio.run(main())