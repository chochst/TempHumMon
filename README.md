# Temperature and Humidity Monitoring System

A Python-based monitoring system for collecting air temperature, humidity, and pressure data using [Zigbee](https://en.wikipedia.org/wiki/Zigbee) sensors through the Zigbee to [MQTT](https://mqtt.org/) bridge [Zigbee2MQTT](https://www.zigbee2mqtt.io/) and the open source MQTT broker [Eclipse Mosquitto](https://mosquitto.org/).


## Prerequisites
### Hardware
This software is to be used with a SONOFF Zigbee 3.0 USB Dongle (ZBDongle-P or ZBDongle-E, for example one like [this](https://sonoff.tech/products/sonoff-zigbee-3-0-usb-dongle-plus-zbdongle-e)).

By design the system works with one or multiple [Aqara Temperature and Humidity Sensors T1](https://www.aqara.com/en/product/temperature-and-humidity-sensor-t1/) but it should work with any temperature and humidity sensors with a Zigbee protocol capability.

### Software
This Software is designed for the Alma Linux OS. Other Red Hat Enterprise Linux based OS might work, but it is not guaranteed. Following packages have to be installed on the machine:

- Python 3.9+
- pnpm package manager
- Mosquitto MQTT broker


## Installation
To set up an Access Point (AP), clone the repository on the desired machine. This setup process will be a walk through to a functioning TempHumMon AP.



## Hardware setup
To ensure that the Dongle has the latest Firmware, it is best to flash it first.

An easy way would be to use the [Sonoff Dongle flasher]{https://dongle.sonoff.tech/sonoff-dongle-flasher/}. It is an online tool that handles everything from detecting the Dongle to flashing it. Due to limited USB Port access in some web browsers, Google Chrome might be used.


## Software Setup
To set up the environment, run in the installation folder:
```bash
bash setup.sh
```

During setup, `Node.js` and `zigbee2mqtt` is downloaded and installed. `Node.js` is a JavaScript runtime environment that enables JavaScript code to be executed outside of a web browser and is used for `zigbee2mqtt`. `Zigbee2mqtt` is the bridge that manages creates the network with a ZigBeeDongle and connects the AP to the mqtt broker `mosquitto`.


TempHumMon.py is also made globally executable and thus can be started anywhere.


For the first start, run `TempHumMon` somewhere. A tmux session will start up and in the bottom pane a zigbee network will be initiated for the first time.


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

