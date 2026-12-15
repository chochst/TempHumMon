import paho.mqtt.client as mqtt
import json
import time

# BROKER = "coldbox01.psi.ch"
TOPIC = "labSensors"
FILE_PATH = "/home/cmspixel/TempHumMon/sensordata.json"
def on_connect(client, userdata, flags, rc):
    print("Connected with result code:", rc)
client = mqtt.Client()
client.on_connect = on_connect
client.connect("129.129.162.92", 1883, 60)
client.loop_start()

print("Publisher started")

with open(FILE_PATH, "r") as f:
    f.seek(0, 2)  # 🔥 go to end (like tail -f)

    while True:
        line = f.readline()

        if not line:
            time.sleep(1)
            continue

        try:
            data = json.loads(line.strip())
            print("Publishing:", data)
            client.publish(TOPIC, json.dumps(data))

        except Exception as e:
            print("Error:", e)