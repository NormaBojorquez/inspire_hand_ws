import asyncio
import json
import websockets
from inspire_sdkpy import inspire_sdk
import subprocess

#WS_HOST_URI = "ws://192.168.123.234:8080"
WS_HOST_URI = "ws://192.168.123.217:8080"
HAND_IP_r = "192.168.123.211" # HAND R
HAND_IP_l = "192.168.123.210" # HAND L

DEVICE_ID_r = 0
DEVICE_ID_l = 1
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
    dt = 1.0 / max(1.0, float(READ_HZ))

    handler_r = inspire_sdk.ModbusDataHandler(ip=HAND_IP_r, LR="r", device_id=DEVICE_ID_r, initDDS=True)
    handler_l = inspire_sdk.ModbusDataHandler(ip=HAND_IP_l, LR="l", device_id=DEVICE_ID_l, initDDS=False)
    await asyncio.sleep(dt)

    loop = asyncio.get_running_loop()

    while True:
        read_r = loop.run_in_executor(None, handler_r.read)
        read_l = loop.run_in_executor(None, handler_l.read)
        data_r, data_l = await asyncio.gather(read_r, read_l)

        obj = {"hand": {"hand_r": data_r, "hand_l": data_l}}
        await ws.send(str(obj))

        await asyncio.sleep(dt)

async def run_subprocess(script, data):
    p = await asyncio.create_subprocess_exec(
        "python", script,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    out, err = await p.communicate((json.dumps(data) + "\n").encode())

    if out:
        print(f"[{script} STDOUT]", out.decode(), flush=True)
    if err:
        print(f"[{script} STDERR]", err.decode(), flush=True)

async def ws_receiver(ws):
    async for msg in ws:
        #print("[CLIENT] RAW:", msg, flush=True)

        try:
            data = json.loads(msg)
        except json.JSONDecodeError:
            #print("[CLIENT] MSG no JSON:", msg, flush=True)
            continue

        await asyncio.gather(
            run_subprocess("ControlSocket_r.py", data),
            run_subprocess("ControlSocket_l.py", data),
        )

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