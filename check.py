import asyncio
from bleak import BleakClient

ADDRESS = "C8:FD:19:36:D6:45" # for windows

async def main():
    async with BleakClient(ADDRESS) as client:
        print("Connected:", client.is_connected)

        # Với Bleak mới: services đã được discover sau khi connect
        svcs = client.services
        if svcs is None:
            print("No services discovered yet. Try reconnect or update bleak.")
            return

        for s in svcs:
            print(f"\n[SVC] {s.uuid}")
            for c in s.characteristics:
                print(f"  [CHR] {c.uuid}  props={c.properties}")

asyncio.run(main())
