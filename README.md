# Temperature and Humidity Monitoring System

A Python-based monitoring system for collecting air temperature, humidity, and pressure data using Zigbee sensors through Zigbee2MQTT and MQTT.

## Prerequisites

- Python 3.9+
- pnpm package manager
- Mosquitto MQTT broker


## Installation

```bash
bash setup.sh
```

During setup, Node.js and zigbee2mqtt is downloaded.
The script is made globally executable.

## Usage

```TempHumMon``` in the terminal at any working directory.


The system will automatically:
- Setup minimal UI with tmux
- Connect to the Zigbee network
- Subscribe to sensor topics
- Create logs for the different programs
- Save sensor data to `sensordata.json`

**Save shutdown* is done with ```Ctrl+C```.


## Data Output

Sensor readings are stored in `sensordata.json` with timestamps. The log files in `logs/` contain detailed operation logs.

## Troubleshooting

If anything does not work, in 95% of all cases there is an issue with the mosquitto port :1883 (port block). To check, run ```lsof -oi :1883```.
If you see something like 
```
COMMAND       PID     USER   FD   TYPE   DEVICE SIZE/OFF NODE NAME
MainThrea 2800248 cmspixel   19u  IPv6 80517919      0t0  TCP localhost:58778->localhost:mqtt (ESTABLISHED)
```
this is the case. You then have to kill this process with ```kill <PID>``` and try again.

- **Sensors not reporting:** Push the button on the sensor once. This causes them to send data.
- **Connection issues:** Check Mosquitto and Zigbee2MQTT logs
- **Permission errors:** Ensure proper permissions for USB devices (Zigbee dongle)


## Contribution

- The output for the ```sensordata.json``` file can be adjusted in ```tools/mosquitto_handler.py```

