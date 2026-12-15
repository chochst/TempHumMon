import subprocess
from . import Zigbee2MQTT as Zigbee2MQTT
from . import mosquitto_handler as mosquitto_handler
from . import mqtt_readout as mqtt_readout
import os
import shutil


def tmux(cmd):
    """Run a tmux command"""
    subprocess.run(f"tmux {cmd}", shell=True, check=True)


def check_tmux():
    # Check whether tmux is installed and accessible
    if shutil.which("tmux") is None:
        print("tmux executable not found in PATH.")
        return False

    try:
        result = subprocess.run(
            ["tmux", "-V"],
            capture_output=True,
            text=True,
            timeout=5
        )

        if result.returncode == 0:
            print(f"Detected tmux: {result.stdout.strip()}")
            return True

        print(f"tmux returned error: {result.stderr}")
        return False

    except (subprocess.SubprocessError, OSError) as e:
        print(f"Could not execute tmux: {e}")
        return False

def session_exists(name):
    """Check if tmux session exists"""
    result = subprocess.run(
        f"tmux has-session -t {name}",
        shell=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    return result.returncode == 0


def setup_tmux(logger):
    """
    Assumes panes are already created:
    - First pane: main Python process
    - Other panes: tails for logs
    """
    verbose = False
    # Initialize services as usual
    Dongle = Zigbee2MQTT.DongleHandler(verbose=verbose)
    MHandler = mosquitto_handler.MosquittoHandler(verbose=verbose)
    MQTTReader = mqtt_readout.MQTTReadout(verbose=verbose)

    # Nothing to do with tmux here — panes already exist
    logger.info("Tmux panes already set up, starting services in main pane...")

    return Dongle, MHandler, MQTTReader


def shutdown(logger):
    logger.info("Shutting down tmux session...")

    # Kill the tmux session and all its processes
    try:
        tmux("kill-session -t TempHumMon")
        logger.info("Tmux session killed successfully.")
    except subprocess.CalledProcessError as e:
        logger.warning(f"Failed to kill tmux session: {e}")