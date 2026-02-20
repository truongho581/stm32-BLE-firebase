import asyncio
import time
from bleak import BleakClient

import firebase_admin
from firebase_admin import credentials, db

ADDRESS = "C8:FD:19:36:D6:45"
UART_CHAR = "0000ffe1-0000-1000-8000-00805f9b34fb"

# ADDRESS = "6AC71BD2-E0A0-C11F-BD81-6F97A101DD05"
# UART_CHAR = "0000ffe1-0000-1000-8000-00805f9b34fb"

SERVICE_ACCOUNT = "serviceAccountKey.json"
DATABASE_URL = "https://ble-stm32-default-rtdb.asia-southeast1.firebasedatabase.app/"

if not firebase_admin._apps:
    cred = credentials.Certificate(SERVICE_ACCOUNT)
    firebase_admin.initialize_app(cred, {"databaseURL": DATABASE_URL})

tele_ref = db.reference("telemetry")
ctl_ref  = db.reference("control")

# control mặc định cho STM32 raw 0..1023 + buzzer manual
if ctl_ref.get() is None:
    ctl_ref.set({"threshold": 500, "buzzer_manual": 0})

buf = ""

def parse_line(line: str) -> dict:
    out = {}
    for part in line.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip().upper()] = v.strip()
    return out

def safe_int(x, default=0):
    try:
        return int(float(x))
    except:
        return default

async def ble_write_line(client: BleakClient, s: str):
    if not s.endswith("\n"):
        s += "\n"
    # write-without-response
    await client.write_gatt_char(UART_CHAR, s.encode("utf-8"), response=False)

def on_notify(sender, data: bytearray):
    global buf
    buf += data.decode(errors="ignore")

    if len(buf) > 4096:
        buf = buf[-1024:]

    while "\n" in buf:
        line, buf = buf.split("\n", 1)
        line = line.strip()
        if not line:
            continue
        if "MQ6" not in line:
            continue

        try:
            kv = parse_line(line)
            payload = {
                "mq6_raw": safe_int(kv.get("MQ6_RAW", 0)),
                "thr": safe_int(kv.get("THR", 0)),
                "alarm": safe_int(kv.get("ALARM", 0)),
                "buz": safe_int(kv.get("BUZ", 0)),
                "ts": int(time.time() * 1000),
                "raw_line": line
            }
            tele_ref.update(payload)
            print("RX->FB:", payload)
        except Exception as e:
            print("Bad line skipped:", repr(line), "err:", e)

async def control_sync_loop(client: BleakClient):
    last_thr = None
    last_buz = None

    while client.is_connected:
        try:
            ctl = ctl_ref.get() or {}
            thr = safe_int(ctl.get("threshold", 500))
            buz = safe_int(ctl.get("buzzer_manual", 0))

            thr = max(0, min(1023, thr))
            buz = 1 if buz != 0 else 0

            if thr != last_thr:
                await ble_write_line(client, f"THR={thr}")
                last_thr = thr
                print("FB->BLE:", f"THR={thr}")

            if buz != last_buz:
                await ble_write_line(client, f"BUZ_MAN={buz}")
                last_buz = buz
                print("FB->BLE:", f"BUZ_MAN={buz}")

        except Exception as e:
            print("control_sync error:", e)
            await asyncio.sleep(2)

        await asyncio.sleep(0.5)

async def run_once():
    async with BleakClient(ADDRESS) as client:
        print("Connected:", client.is_connected)
        await client.start_notify(UART_CHAR, on_notify)
        print("Listening + control sync...")
        await control_sync_loop(client)

async def main():
    while True:
        try:
            await run_once()
        except Exception as e:
            print("BLE error:", e)
        print("Reconnecting in 2s...")
        await asyncio.sleep(2)

asyncio.run(main())
