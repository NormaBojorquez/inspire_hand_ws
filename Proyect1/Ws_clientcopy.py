import asyncio
import json
import time
import websockets
from inspire_sdkpy import inspire_sdk
import subprocess

import numpy as np

#WS_HOST_URI = "ws://192.168.123.234:8080"
WS_HOST_URI = "ws://192.168.123.216:8080"
HAND_IP_r = "192.168.123.211"
HAND_IP_l = "192.168.123.210"
DEVICE_ID_r = 0
DEVICE_ID_l = 0
LR = "r"
LL = "l"

READ_HZ = 200
SEND_HZ = 30
RETRY_SEC = 1.0

SET_ANGLE = 800
SET_POSITION = 400
SET_FORCE = 500
SET_SPEED = 1000

Angle = [
    SET_ANGLE,
    SET_ANGLE,
    SET_ANGLE,
    SET_ANGLE,
    SET_ANGLE,
    SET_ANGLE,
]

Position = [
    SET_POSITION,
    SET_POSITION,
    SET_POSITION,
    SET_POSITION,
    SET_POSITION,
    SET_POSITION,
]

Force = [
    SET_FORCE,
    SET_FORCE,
    SET_FORCE,
    SET_FORCE,
    SET_FORCE,
    SET_FORCE,
]

Speed = [
    SET_SPEED,
    SET_SPEED,
    SET_SPEED,
    SET_SPEED,
    SET_SPEED,
    SET_SPEED,
]

async def ws_sender(ws):
    handler_r = inspire_sdk.ModbusDataHandler(ip=HAND_IP_r, LR=LR, device_id=DEVICE_ID_r)
    #handler_l = inspire_sdk.ModbusDataHandler(ip=HAND_IP_l, LR=LL, device_id=DEVICE_ID_l)
    await asyncio.sleep(0.5)

    loop = asyncio.get_running_loop()
    dt = 1.0 / max(1.0, float(READ_HZ))

    while True:
        data_dict_r = await loop.run_in_executor(None, handler_r.read)
        await ws.send(str(data_dict_r))
        await asyncio.sleep(0.)
        
        #data_dict_l = await loop.run_in_executor(None, handler_l.read)
        #await ws.send(str(data_dict_l))
        #await asyncio.sleep(0.)

async def ws_receiver(ws):
    async for msg in ws:
        try:
            data = json.loads(msg)

            print("[CLIENT] Data:", data)
            process = subprocess.Popen(
                ["python", "ControlSocket_r.py"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            stdout, stderr = process.communicate(json.dumps(data))

            if stdout:
                print(stdout) #msg del subproceso

            if stderr:
                print(stderr) #msg de error en el subproceso

        except json.JSONDecodeError:
            print("[CLIENT] MSG (no JSON):", msg)
            continue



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
    #asyncio.create_task(read_hand_loop())
    await connect_loop()

if __name__ == "__main__":
    asyncio.run(main())