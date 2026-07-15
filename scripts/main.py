
from . import logger_handler as logger_handler
from . import Zigbee2MQTT as Zigbee2MQTT
from . import mosquitto_handler as mosquitto_handler
from . import mqtt_readout as mqtt_readout
from . import tmux_handler as tmux_handler
import asyncio
import time
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent.parent


def setup(logger):
    if len(sys.argv) > 1 and sys.argv[1] == "tmux":
        verbose = False
        logger.info("Running in tmux mode. Starting services with tmux handler...")
    else:
        verbose = True
        logger.info("tmux is not installed. Starting services in the main process...")

    Dongle = Zigbee2MQTT.DongleHandler(verbose=verbose, parent_dir=SCRIPT_DIR)     # No outfile or lock needed for the dongle handler, so these are set to None
    logger.info("Zigbee2MQTT handler initialized successfully.")
    MHandler = mosquitto_handler.MosquittoHandler(verbose=verbose, parent_dir=SCRIPT_DIR)  # No outfile or lock needed for the mosquitto handler, so these are set to None
    logger.info("Mosquitto handler initialized successfully.")
    MQTTReader = mqtt_readout.MQTTReadout(verbose=verbose, parent_dir=SCRIPT_DIR)
    logger.info("MQTT readout handler initialized successfully.")

    return Dongle, MHandler, MQTTReader


async def run(logger, services):
    logger.info("Starting services...")

    for service in services:
        logger.info(f"Starting {service.__class__.__name__}...")
        await service.start()
        logger.info(f"{service.__class__.__name__} started successfully.")

    logger.info("All services started successfully.")


def initiate_shutdown(logger, services):
    logger.info("Shutting down services...")

    for service in services:
        logger.info(f"Shutting down {service.__class__.__name__}...")
        service.shutdown()
        logger.info(f"{service.__class__.__name__} shut down successfully.")

    logger.info("All services shut down successfully. Exiting. Have a great day!")

    time.sleep(3)
    tmux_handler.shutdown(logger)


def heartbeat(interval=60):
    # TODO: Implement a heartbeat function to check if the processes are still running and restart them if necessary
    raise NotImplementedError("The heartbeat function has not been implemented yet.")


if __name__=="__main__":
    print("MAIN.py started as main process...")
    LOGGER_FILENAME = str(SCRIPT_DIR / "logs" / "TempHumMon.log")
    logger = logger_handler.setup(name="MAIN", filename=LOGGER_FILENAME)
    logger.info("Starting MQTT readout script")
    logger.info(f"Logger at {LOGGER_FILENAME}")
    Dongle, MHandler, MQTTReader = setup(logger)

    try:
        asyncio.run(run(logger, [MHandler, Dongle, MQTTReader]))

        while True:
            heartbeat()
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("====== Shutdown initiated by user ======")
        initiate_shutdown(logger, [Dongle, MHandler, MQTTReader])
        logger.info("Shutdown completed successfully. Have a nice day!")


    except Exception as e:
        logger.error(f"An error occurred: {e}")
        logger.info("Attempting to shut down processes before exiting...")
        initiate_shutdown(logger, [Dongle, MHandler, MQTTReader])
        logger.info("Shutdown completed successfully. Have a nice day!")

