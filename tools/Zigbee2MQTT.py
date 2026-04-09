import subprocess
import threading
import os
import signal
import time
from . import logger_handler

class DongleHandler:
    def __init__(self, verbose=True, parent_dir=None):
        """
        Handler for the Zigbee2MQTT dongle. 
        Responsible for starting and stopping the dongle and handling its output.
        Args:
            logger: Logger object for logging messages
        """
        self.parent_dir = parent_dir
        
        self.logger = logger_handler.setup(name=__name__.split('.')[-1], filename=str(parent_dir / 'logs' / 'TempHumMon.log'), level=logger_handler.logging.INFO, verbose=verbose)
        # Separate logger for the output of the Zigbee2MQTT process to avoid cluttering the main log file
        self.pipelogger = logger_handler.setup(name=__name__.split('.')[-1]+'_pipe', filename=str(parent_dir / 'logs' / 'Zigbee2MQTT.log'), level=logger_handler.logging.INFO, verbose=verbose)
        self.threads = []
        self.pid = None
        self._running = False


    def pipehandler(self, pipe):
        """
        Reads the output from the Zigbee2MQTT process and logs it.
        This is run in a separate thread to avoid blocking the main thread.
        """
        try:
            for line in iter(pipe.readline, ''):  # '' is EOF for text mode
                if not line:
                    break
                self.pipelogger.info(line.rstrip())
        except Exception as e:
            self.logger.warning(f"Pipe handler exited: {e}")
        finally:
            pipe.close()



        
    async def start(self):
        """
        Starts the Zigbee2MQTT process and sets up threads to handle its output.
        """
        self.logger.info("Starting Zigbee2MQTT with pnpm...")

        # Start the Zigbee2MQTT process using pnpm in an xterm window
        process = subprocess.Popen(['pnpm', 'start'], 
                                    cwd=self.parent_dir / "zigbee2mqtt", 
                                    stdout=subprocess.PIPE, 
                                    stderr=subprocess.PIPE,
                                    bufsize=1,
                                    text=True, 
                                    preexec_fn=os.setsid)
        

        self._running = True

        # Start threads to handle stdout and stderr
        listener_thread = threading.Thread(target=self.pipehandler, args=(process.stdout,), daemon=True)
        listener_thread.start()
        error_thread = threading.Thread(target=self.pipehandler, args=(process.stderr,), daemon=True)
        error_thread.start()

        
        self.logger.info("Zigbee2MQTT started successfully with pnpm")
        self.threads = [listener_thread, error_thread]
        self.pid = process.pid

        return 0

    def shutdown(self):
        self._shutdown(self.logger, self.pid, self.threads)

    def _shutdown(self, logger, pid, threads):
        """
        Gracefully shuts down the Zigbee2MQTT process and waits for the threads to finish.
        
        Args:
            logger: Logger object for logging messages
            pid: Process ID of the Zigbee2MQTT process
            threads: List of threads handling the output of the Zigbee2MQTT process
        """
        self._running = False

        logger.info("Shutting down Zigbee2MQTT...")

        try:
            os.killpg(os.getpgid(pid), signal.SIGTERM)
            logger.info("Zigbee2MQTT shut down successfully.")

        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to shut down Zigbee2MQTT: {e}")

        # Wait for threads to finish in order to avoid orphaned threads
        for thread in threads:
            thread.join()
