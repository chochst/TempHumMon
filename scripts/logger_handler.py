import logging
import os
import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent


def setup(name=__name__, filename="output.log", level=logging.DEBUG, verbose=True):
    """
    Initiates and returns a logger that catcprint(config)hes all 
    terminal output as well as all logging.<LEVEL> messages 
    and saves it in the file at <filename>
    """
    # Get logger
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if verbose:
        # Set streamhandler responsible for terminal output
        ch = logging.StreamHandler()
        ch.setLevel(level)

    log_dir = (SCRIPT_DIR / "../logs").resolve()
    log_dir.mkdir(parents=True, exist_ok=True)
        
    if os.path.exists(filename):
        newpath = os.path.join(*filename.split('/')[:-1], "archive", filename.split('/')[-1])
        newname = "/" +newpath[:-4] + "_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S") + ".log"
        print(f"Archiving old log file {filename} to {newname}")
        os.makedirs(os.path.dirname(newname), exist_ok=True)
        os.rename(filename, newname)


    # Set filehandler responsible for file output
    fh = logging.FileHandler(filename, mode="a")
    fh.setLevel(level)

    # Format both handlers
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s", datefmt= "%Y-%m-%d %H:%M:%S")
    if verbose:
        ch.setFormatter(formatter)
    fh.setFormatter(formatter)
    
    # Add both handlers to the logger
    if not logger.handlers:
        if verbose:
            logger.addHandler(ch)
        logger.addHandler(fh)

    logger.info("Logger setup successful. All further messages will be dispalyed here and saved in {0}".format(filename))

    return logger