#!/usr/bin/env python

import sys
import scripts.tmux_handler as tmux_handler
import subprocess
import time
from pathlib import Path

SESSION = "TempHumMon"
SCRIPT_DIR = Path(__file__).resolve().parent
MAIN_DIR = str(SCRIPT_DIR / 'scripts/main.py')
print(MAIN_DIR)

def check_publisher():
    return subprocess.run(["pgrep", "-f", "sensor_publisher"], stdout=subprocess.DEVNULL).returncode == 0


def wait_for_session(session_name, timeout=15):
    """Wait until a tmux session exists or timeout."""

    start = time.time()

    while time.time() - start < timeout:

        result = subprocess.run(
            ['tmux', 'has-session', '-t', session_name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        if result.returncode == 0:
            print(f"Session {session_name} is ready.")
            return True

        time.sleep(0.1)

    raise RuntimeError(
        f"Session {session_name} did not start within {timeout}s."
    )


if __name__ == "__main__":

    import shutil

    print("sys.executable:", sys.executable)
    print("python3:", shutil.which("python3"))

    publisher_active = check_publisher()
    pub_PID = None
    if not publisher_active:
        pub_proc = subprocess.Popen([sys.executable, "scripts/sensor_publisher.py"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True
        )
        pub_PID = pub_proc.pid
        print(f"Successfully started sensor_publisher.py at PID {pub_PID}")

    else:
        print("Detected running instance of sensor_publisher.py. Will not start another one.")


    if tmux_handler.check_tmux():
        print(f"Running TempHumMon in tmux session '{SESSION}'...")

        # Create session if it does not exist
        result = subprocess.run(['tmux', 'has-session', '-t', SESSION],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode != 0:
            print("No existing tmux session found. Creating new session...")
            # Error message in the case of a crash is saved in ./logs/main.log
            cmd = [
                "tmux", "new-session",
                "-d",
                "-s", SESSION,
                sys.executable,
                "-m", "scripts.main",
                "--tmux"
            ]

            if pub_PID is not None:
                cmd.extend(["--pub_PID", str(pub_PID)])

            subprocess.run(
                cmd,
                cwd=SCRIPT_DIR,
                capture_output=False,
                text=True
            )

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

        cmd = [sys.executable, "-m", "scripts.main"]
        if pub_PID is not None:
            cmd.extend(["--pub_PID", str(pub_PID)])

        subprocess.run(cmd, cwd=SCRIPT_DIR, check=True)
