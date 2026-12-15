import asyncio
import json
from gmqtt import Client

BROKER = "129.129.162.92"
TOPIC = "labSensors"
FILE_PATH = "/home/cmspixel/TempHumMon/sensordata.json"


def on_connect(client, flags, rc, properties):
    print("Connected with result code:", rc)


async def main():
    client = Client("sensor_publisher-cleanroom")
    client.on_connect = on_connect

    await client.connect(BROKER, port=1883, keepalive=60)

    print("Publisher started")

    try:
        with open(FILE_PATH, "r") as f:
            f.seek(0, 2)  # Go to end (like tail -f)

            while True:
                line = f.readline()

                if not line:
                    await asyncio.sleep(1)
                    continue

                try:
                    data = json.loads(line.strip())
                    print("Publishing:", data)
                    client.publish(TOPIC, json.dumps(data))

                except Exception as e:
                    print("Error:", e)

    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
