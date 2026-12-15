#!/usr/bin/env bash

import sys
import scripts.tmux_handler as tmux_handler
import subprocess
import time
from pathlib import Path

SESSION = "TempHumMon"
SCRIPT_DIR = Path(__file__).resolve().parent
MAIN_DIR = str(SCRIPT_DIR / 'scripts/main.py')
#print(MAIN_DIR)

def check_publisher():
    return subprocess.run(["pgrep", "-f", "sensor_publisher"], stdout=subprocess.DEVNULL).returncode == 0


def wait_for_session(session_name, retry=5, timeout=15):
    """Wait until a tmux session exists or timeout (seconds)."""
    start = time.time()
    retry_time = retry
    while True:
        #r = subprocess.run(['tmux', 'list-sessions'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        #print(f"Current tmux sessions: {r.stdout.decode().strip()}")
        result = subprocess.run(['tmux', 'has-session', '-t', session_name],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode == 0:
            print(f"Session {session_name} is ready.")
            break
        if time.time() - start > retry_time:
            print(f"Session {session_name} not found after {retry}s. Retrying initiation...")
            subprocess.run(['tmux', 'new-session', '-d', '-s', session_name, sys.executable, str(SCRIPT_DIR / 'scripts/main.py'), 'tmux'], check=True)
            retry_time += retry
        if time.time() - start > timeout:
            raise RuntimeError(f"Session {session_name} did not start within {timeout}s. Check the logs for errors.")
        time.sleep(0.1)


if __name__ == "__main__":

    publisher_active = check_publisher()
    if not publisher_active:
        pub_proc = subprocess.Popen([sys.executable, "scripts/sensor_publisher.py"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True
        )
        print(f"Successfully started sensor_publisher.py at PID {pub_proc.pid}")

    else:
        print("Detected running instance of sensor_publisher.py. Will not start another one.")


    if tmux_handler.check_tmux():
        print(f"Running TempHumMon in tmux session '{SESSION}'...")

        # Create session if it does not exist
        result = subprocess.run(['tmux', 'has-session', '-t', SESSION],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode != 0:
            print("No existing tmux session found. Creating new session...")
            subprocess.run(["tmux", "new-session", "-d", "-s", SESSION, "sh", "-c", f'{sys.executable} "-m" "scripts.main" tmux'], check=True)         # Error message in the case of a crash is saved in ./logs/main.log
            #subprocess.run([sys.executable, str(SCRIPT_DIR / 'MAIN.py'), 'tmux'], check=True)
            time.sleep(1)
            wait_for_session(SESSION)

        time.sleep(1)

        # Set up panes for logs
        subprocess.run(['tmux', 'split-window', '-v', '-t', SESSION, f"tail -f {SCRIPT_DIR / 'logs/mqtt_readout.log'}"], check=True)
        subprocess.run(['tmux', 'split-window', '-h', '-t', SESSION, f"tail -f {SCRIPT_DIR / 'logs/Zigbee2MQTT.log'}"], check=True)

        # Arrange panes in tiled layout
        subprocess.run(['tmux', 'select-layout', '-t', SESSION, 'tiled'], check=True)

        # Select the main pane for the Python process
        subprocess.run(["tmux", "select-pane", "-t", f"{SESSION}:0.0"])

        # Attach to session
        subprocess.run(['tmux', 'attach', '-t', SESSION], check=True)

    else:
        print("tmux is not installed. Starting TempHumMon in the main process...")
        subprocess.run([sys.executable, str(SCRIPT_DIR / 'TempHumMon.py')], check=True)

