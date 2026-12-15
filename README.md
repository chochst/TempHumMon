# Temperature and Humidity Monitoring System

A Python-based monitoring system for collecting air temperature, humidity, and pressure data using [Zigbee](https://en.wikipedia.org/wiki/Zigbee) sensors through the Zigbee to [MQTT](https://mqtt.org/) bridge [Zigbee2MQTT](https://www.zigbee2mqtt.io/) and the open source MQTT broker [Eclipse Mosquitto](https://mosquitto.org/).

Short installation guide:

```bash
git clone https://gitlab.cern.ch/psi/temphummon
cd TempHumMon
bash setup.sh
TempHumMon
```

And then follow the steps for the [first run](#first-run).


## Prerequisites

### Hardware

This software is to be used with a SONOFF Zigbee 3.0 USB Dongle (ZBDongle-P or ZBDongle-E, for example one like [this](https://sonoff.tech/products/sonoff-zigbee-3-0-usb-dongle-plus-zbdongle-e)) as the **Zigbee coordinator (ZC)**.

By design the system works with one or multiple [Aqara Temperature and Humidity Sensors T1](https://www.aqara.com/en/product/temperature-and-humidity-sensor-t1/) but it should work with any temperature and humidity sensors that are Zigbee compatible. These devices are the **Zigbee end devices (ZED)**.

### Software

This Software is designed for the Alma Linux OS. Other Red Hat Enterprise Linux based OS might work, but it is not guaranteed. Following packages have to be installed on the machine:

- Python 3.9+
- pnpm package manager
- Mosquitto MQTT broker



## Installation

To set up an Zigbee network using a ZBDongle, clone the repository on the desired machine by running `git clone https://gitlab.cern.ch/psi/temphummon`. This setup process will be a walk through to a functioning TempHumMon AP.

### Hardware setup

To ensure that the Dongle has the latest Firmware, it is best to flash it first.

An easy way would be to use the [Sonoff Dongle flasher](https://dongle.sonoff.tech/sonoff-dongle-flasher/). It is an online tool that handles everything from detecting the Dongle to flashing it. Due to limited USB Port access in some web browsers, Google Chrome might be used.

### Software setup

To set up the environment, run in the installation folder:

```bash
bash setup.sh
```

During setup, `Node.js` and `zigbee2mqtt` is downloaded and installed. `Node.js` is a JavaScript runtime environment that enables JavaScript code to be executed outside of a web browser and is used for `zigbee2mqtt`. `Zigbee2mqtt` is the bridge that manages creates the network with a ZigBeeDongle and connects the AP to the mqtt broker `mosquitto`.


TempHumMon.py is also made globally executable and thus can be started anywhere.


### First run

For the first start, run `TempHumMon` somewhere. A tmux session will start up and at the bottom pane a zigbee network will be initiated for the first time. In the flurry of messages will be a localhost port link (usually port 1883) that leads to the onboarding page for the zigbee network.
![Zigbee Onboarding page](./media/Zigbee2MQTT_Onboarding-general.png)
*Onboarding page for the Zigbee network with the first few configuration selectors.*


Usually, most of the settings are detected automatically if the Coordinator is plugged in. If not, select the correct Coordinator, then the rest should be adjusted automatically. For simple use, it is sufficient to leave the settings on default. For easiest possible network control it is **highly recommended** to **enable the frontend** under the "Frontend" settings.

![Zigbee frontend enabled](./media/Zigbee2MQTT_Onboarding-frontend_enabled.png)
*Enabling the frontend strongly simplifies the control of the network.*

Clicking "Submit" at the bottom creates the Zigbee network. This network is saved in `TempHumMon/zigbee2mqtt` and will be activated each time `TempHumMon` is executed, i.e. the setup only has to be done once. If the setup is successful, the frontend is opened on port 8080 or the port that was selected during the onboarding.

![Zigbee frontend](media/Zigbee2MQTT_frontend.png)
*Zigbee network frontend after successful onboarding.*

#### Device pairing

To pair a new Zigbee device with the Coordinator using the frontend, both devices have to be set in pairing mode. For the coordinator, this can be done by clicking "Permit join" in the frontend, and the sensor, depending on the model, can be put in pairing mode by pressing the only button on the sensor for 5s.

After pairing, don't forget to add the devices to `config.toml` or else it doesn't get caught and written to `sensordata.json`.


## Usage

`TempHumMon` in the terminal at any working directory.


The system will automatically:
- Setup minimal UI with tmux
- Connect to the Zigbee network
- Subscribe to sensor topics
- Create logs for the different programs
- Save sensor data to `sensordata.json`

**Save shutdown** is done with `Ctrl+C`.

### Configuration

The configuration file `config.toml` is used by `mqtt_readout.py` to connect to the different mqtt topics to read out the data. The only thing that should be changed in this file are the devices. The names should be the same as the names in the Zigbee network. Those names can be seen in the frontend or in the Zigbee configuration file.

#### Zigbee configuration

Zigbee2MQTT creates a config file `TempHumMon/zigbee2mqtt/data/configuration.yaml`. This allows the configuration of the network without a frontend. One important setting is `frontend: endabled: true` as it enables the frontend without repeating the whole onboarding process.


## Data Output

Sensor readings are stored in `sensordata.json` with timestamps. The log files in `logs/` contain detailed operation logs.
The output format for `sensordata.json` can be adjusted in `tools/mosquitto_handler.py`.


## Troubelshooting

For troubleshooting it is helpful to understand the project architecture. The user should normally only interact with the green files.


![TempHumMon roadmap](media/TempHumMon_roadmap.png)

### No tmux session found:

This error is most likely caused when the subprocess that is run by tmux (main.py) crashes. To find out which script crashed, check the logs.

### Mosquitto port 1883 block:

The mosquitto handler should notice if there is already a mosquitto process running on port 1883. If there still is an issue with mosquitto, it is likely that port 1883 is already blocked. To check, run `lsof -oi :1883`.
If the output looks like 

```
COMMAND       PID     USER   FD   TYPE   DEVICE SIZE/OFF NODE NAME
MainThrea 2800248    <USER>  19u  IPv6 80517919      0t0  TCP localhost:58778->localhost:mqtt (ESTABLISHED)
```

this is the case. You then have to kill this process with `kill <PID>` and try again.

### Continuous disconnection and reconnection from mosquitto ([TRYING WRITE TO CLOSED SOCKET])

This is caused when the mqtt broker, in our case mosquitto, is killed and restarted repeatedly. 

This is caused by systemd restarting the Mosquitto broker every three minutes due to a watchdog timeout. Mosquitto 2.0.23 does not natively support the watchdog notifications expected by the service configuration.

One way to solve this is to disable the systemd watchdog by creating a service configuration override:

```bash
sudo systemctl edit mosquitto
```

Add the following lines above the commented reference configuration:

```ini
[Service]
WatchdogSec=0
```

Save the file and restart Mosquitto:

```bash
sudo systemctl daemon-reload
sudo systemctl restart mosquitto
```

### Further issues are:

- **Sensors not reporting:** Push the button on the sensor once. The Aqara sensors used in this project only send when the measured values change a certain amount and data cannot be requested by the coordinator.
- **Connection issues:** Check Mosquitto and Zigbee2MQTT logs
- **Permission errors:** Ensure proper permissions for USB devices (Zigbee dongle)


