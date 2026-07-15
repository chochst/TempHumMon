import socket
import subprocess
import sys, select, termios, tty
import time
import signal
import os
from . import logger_handler as logger_handler
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent

class MosquittoHandler:
    def __init__(self, verbose=True, parent_dir=None):
        self.parent_dir = parent_dir
        self.logger = logger_handler.setup(name=__name__.split('.')[-1], filename=str(parent_dir / 'logs' / 'mosquitto.log'), level=logger_handler.logging.INFO, verbose=verbose)
        self.pid = None
        self.htype = None


    def mosquitto_running(self):
        """
        Check if the Mosquitto broker is running by trying to connect to its default port.

        Returns:
            bool: True if the broker is running, False otherwise.
        """
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)  # prevent hanging

            result = sock.connect_ex(("localhost", 1883))

        if result == 0:
            self.logger.info("Check: Mosquitto broker is running.")
            return True
        else:
            self.logger.warning("Check: Mosquitto broker is not running.")
            return False


    def _key_pressed(self):
        # Check if a key has been pressed without blocking
        dr, _, _ = select.select([sys.stdin], [], [], 0)
        return dr != []

    def _interrupt_countdown(self, seconds=20):
        """
        Countdown that can be interrupted by pressing any key. 
        Used to give the user the option to start Mosquitto with systemctl instead of as a background process.

        Returns:
            bool: True if interrupted, False otherwise.
        """
        fd = sys.stdin.fileno()  # file descriptor for stdin
        old_settings = termios.tcgetattr(fd)  # save current terminal settings

        try:
            # Switch terminal to raw mode (no buffering, no ENTER needed)
            tty.setcbreak(fd)

            for i in range(seconds, 0, -1):
                # Check if user pressed a key
                if self._key_pressed():
                    self.logger.info("\nInterrupted manual Mosquitto startup. Initiating Mosquitto startup with systemctl...")
                    return True
                
                # move cursor up one line, clear line
                sys.stdout.write('\x1b[1A\x1b[2K')
                sys.stdout.flush()
                self.logger.info(f"\rManual Mosquitto startup in {i} seconds...")
                time.sleep(1)
        finally:
            # Restore original terminal settings (important!)
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

        return False


    def _start_mosquitto(self):
        """
        Start the Mosquitto broker either as a background process or with systemctl, depending on user input.
        Should not be called directly, use setup() instead.
        setup() checks if the broker is already running before starting it.

        Returns:
            tuple: (pid, htype) where pid is the process ID of the started broker and htype is the type
        """
        self.logger.info("Starting Mosquitto without systemctl. Press any key to start it with systemctl.")
        interrupted = self._interrupt_countdown()

        if not interrupted:
            self.logger.info("Starting Mosquitto broker as a background process...")
            try:
                process = subprocess.Popen(['mosquitto'], preexec_fn=os.setsid)      # Cannot run systemctl due to permission issues. Instead, mosquitto is started as a daemon
                time.sleep(3)      # Wait a bit to give the broker time to start

                # Confirmation that the broker started successfully
                if self.mosquitto_running():
                    self.logger.info("Mosquitto broker started successfully as a background process.")
                    htype = "man"       # Note that this is not a real handler and restarting as well as stopping has to be done manually
                    return process.pid, htype
                else:
                    raise Exception("Mosquitto broker did not start successfully.")
                
            except subprocess.CalledProcessError as e:
                self.logger.error(f"Failed to start Mosquitto broker: {e}")
                exit()


        elif interrupted:
            try:
                self.logger.info("Starting Mosquitto broker with systemctl...")
                process = subprocess.Popen(['sudo', 'systemctl', 'start', 'mosquitto'], preexec_fn=os.setsid)

                # Confirmation that the broker started successfully
                if self.mosquitto_running():
                    self.logger.info("Mosquitto broker started successfully with systemctl.")
                    htype = "ctl"
                    return process.pid, htype
                else:
                    raise Exception("Mosquitto broker os.killpg(os.getpgid(process.pid), signal.SIGTERM)did not start successfully with systemctl.")
                
            except subprocess.CalledProcessError as e:
                self.logger.error(f"Failed to start Mosquitto broker with systemctl: {e}")
                exit()


    async def start(self):
        if self.mosquitto_running():
            return
        else:
            self.pid, self.htype = self._start_mosquitto()

        return 0


    def shutdown(self):
        """
        Shut down the Mosquitto broker depending on how it was started.
        If it was started as a background process, it is killed using its PID.
        If it was started with systemctl, it is stopped with systemctl.
        """
        if self.pid is None or self.htype is None:
            self.logger.warning("Mosquitto broker was not started by this handler. Skipping shutdown.")
            return
        
        self.logger.info("Initiating Mosquitto shutdown...")
        
        time.sleep(2)      # Wait a bit to ensure all MQTT messages are processed before shutting down the broker

        # Shutdown background process with kill
        if self.htype == "man":
            self.logger.info("Shutting down Mosquitto broker started as a background process...")

            try:
                os.killpg(os.getpgid(self.pid), signal.SIGTERM)
                self.logger.info("Mosquitto broker shut down successfully.")

            except subprocess.CalledProcessError as e:
                self.logger.error(f"Failed to shut down Mosquitto broker: {e}")


        # Shutdown with systemctl. Might require sudo permissions
        elif self.htype == "ctl":
            self.logger.info("Shutting down Mosquitto broker started with systemctl...")

            try:
                subprocess.run(['sudo', 'systemctl', 'stop', 'mosquitto'], check=True)
                self.logger.info("Mosquitto broker shut down successfully with systemctl.")

            except subprocess.CalledProcessError as e:
                self.logger.error(f"Failed to shut down Mosquitto broker with systemctl: {e}")
