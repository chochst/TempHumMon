from . import logger_handler as logger_handler
import asyncio
import json
from datetime import datetime
from gmqtt import Client as MQTTClient
import toml
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent

class MQTTReadout:
    def __init__(self, verbose=True, parent_dir=None, configfile=str(SCRIPT_DIR / "../config.toml")):

        logname = __name__.split('.')[-1]
        self.logger = logger_handler.setup(name=logname, filename=str(parent_dir / 'logs' / f"{logname}.log"), level=logger_handler.logging.INFO, verbose=verbose)
        self.client = None


        self.configure(configfile)
        self.outfile = str(parent_dir / "../sensordata.json")


    def _create_on_message(self, outfile, lock):
        # This decorator allows to pass args
        async def on_message(client, topic, payload, qos, properties):
            """
            Handles incoming MQTT messages, extracts sensor data, logs it, and saves it to a file.
            This is the place where the format of the output can be changed.
            """
            # timestamp
            now = datetime.now()
            nowstr = now.strftime("%Y-%m-%d %H:%M:%S")

            try:
                sensordata = json.loads(payload.decode())
            except Exception as e:
                self.logger.error(f"Error decoding JSON payload: {e}")
                return


            ################################
            # JSON output formatting START #
            ################################
            # The outdict is built step by step
            # in order to handle missing keys in 
            # the payload without crashing
            outdict = {
                "sensor": topic.rsplit("/", 1)[-1],
                "datetime": nowstr,
            }

            # Build main sensor fields safely, handling missing keys
            payload_fields = ["temperature", "humidity", "pressure"]
            for field in payload_fields:
                try: 
                    outdict[field] = sensordata[field]
                except KeyError:
                    outdict[field] = None
                    #self.logger.warning(f"Missing '{field}' in payload")

            # Build device status fields safely, handling missing keys
            device_status_fields = ["battery", "linkquality", "voltage", "power_outage_count"]
            outdict["device_status"] = {}

            for field in device_status_fields:
                try:
                    outdict["device_status"][field] = sensordata[field]
                except KeyError:
                    outdict["device_status"][field] = None
                    #self.logger.warning(f"Missing device_status '{field}' in payload")

            # Pretty output string for terminal, using N/A for missing values. DO NOT TOUCH
            datalen = 12
            outstring = f'{outdict["sensor"]:<12}{sensordata.get("temperature", "N/A"):>15}{sensordata.get("humidity", "N/A"):>12}{sensordata.get("pressure", "N/A"):>10}{sensordata.get("battery", "N/A"):>10}{sensordata.get("linkquality", "N/A"):>12}'
            
            self.logger.info(outstring)


            # Lock avoids corrupted outfile as this function is called asynchronous. Can be touched.
            async with lock:
                with open(outfile, "a") as file:
                    json.dump(outdict, file, ensure_ascii=False)
                    file.write("\n")

            
            ###############################
            # JSON output formatting STOP #
            ###############################

        return on_message




    def _create_on_disconnect(self, client, host, logger, outfile, max_retries):
        # This decorator allows to pass logger, outfile and lock
        def on_disconnect(client, userdata):
            """
            Tries reconnection max_retries times. 
            The delay between the retries increases exponentionally after each retry.
            """

            logger.error("Client disconnected. Trying to reconnect...")
            delay = 1

            for attempt in range(max_retries):
                try:
                    client.connect(host)      # Reconnection try
                    logger.info("Connected to MQTT broker")
                    return True

                except Exception as e:
                    logger.warning(f"Connection failed ({attempt+1}/{max_retries}): {e}")
                    logger.info(f"Retrying in {delay} seconds...")

                    asyncio.sleep(delay)
                    delay = min(delay * 2, 60)  # exponential backoff, capped at 60s

            logger.error(f"Could not connect to broker after {max_retries} attempts.")
            return False
        
        return on_disconnect



    async def _setup(self, clientname, host, devices, basetopic, datafile):
        """
        First, connects to the MQTT broker.
        Then, connects to host.
        Lastly, subscribes to the topics of the devices and waits for messages.
        Args:
            clientname:     Name of the MQTT client, can be set to anything
            host:           Hostname or IP address of the MQTT broker, e.g. "localhost"
            devices:        List of device names, e.g. ["Cleanroom", "Lab"]
            basetopic:      Base topic for the devices, e.g. "zigbee2mqtt",
            datafile:       Path to the data file where the sensor data will be stored, e.g. "../sensordata.json"
        """
        # Lock to avoid data corruption in output file
        outfile_lock = asyncio.Lock()

        # Set this script as a legitimate mqtt client
        client = MQTTClient(clientname)
        client.on_message = self._create_on_message(datafile, outfile_lock)
        client.on_disconnect = self._create_on_disconnect(client, host, self.logger, datafile, max_retries = 10)
        self.logger.info(f"Initialized client as {clientname}")

        # Connect to host
        retries = 10
        for i in range(retries):        # Variable amount of tries if no success
            try:
                self.logger.info("Connecting to host...")
                await client.connect(host)
                break
            except Exception as e:
                self.logger.warning("Client connection not successful. Retrying {0}/10".format(i))
                if i == retries-1:
                    self.logger.error("Client connection not possible. Exit program")
                    exit()      # Program exits if the connection was not possible

        self.logger.info("Successfully connected to host {host}")

        # Subscribe to each device
        for dev in devices:
            topic = f"{basetopic}/{dev}"
            client.subscribe(topic, qos=1)
            self.logger.info(f"Subscribed to topic {topic}")

        self.logger.info(f"{'Sensor':<12}{'Temperature':<15}{'Humidity':<12}{'Pressure':<10}{'Battery':<10}{'Linkquality':<12}")

        await asyncio.Event().wait()    # Needed to keep the script running


    def configure(self, filename):
        """
        Configures the Zigbee2MQTT dongle with the given configuration file.
        """
        self.logger.info(f"Loading Zigbee2MQTT configuration with {filename}...")
        try:
            with open(filename, 'r') as f:
                config = toml.load(f)
                self.logger.info(config)
                

            self.devices = config.get("devices", [])

            connection_data = config.get("MQTT", {})
            self.host = connection_data.get("host", "localhost")
            self.clientname = connection_data.get("clientname", "pythonMQTTlistener")
            self.basetopic = connection_data.get("basetopic", "zigbee2mqtt")

            self.logger.info(f"Zigbee2MQTT configuration loaded successfully from {filename}.")

        except Exception as e:
            self.logger.error(f"Failed to load Zigbee2MQTT configuration from {filename}: {e}")
            exit()



    async def start(self):
        await self._setup(self.clientname, self.host, self.devices, self.basetopic, self.outfile)
        return 0
    
    def shutdown(self):
        # No shutdown procedure needed, as the MQTT client will automatically try to reconnect if the connection is lost
        pass



if __name__ == "__main__":
    mqtt_reader = MQTTReadout()
    mqtt_reader.start()