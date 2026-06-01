import os
import logging
from logging.handlers import RotatingFileHandler
from rich.logging import RichHandler

# Set up paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FILE_PATH = os.path.join(os.path.dirname(BASE_DIR), "trading_bot.log")

def setup_logging(verbose: bool = False) -> logging.Logger:
    """
    Sets up logging with two handlers:
    - A rotating file handler that writes everything (DEBUG+) to trading_bot.log
    - A rich console handler for clean terminal output
    """
    logger = logging.getLogger("trading_bot")
    
    # Avoid duplicate handlers if setup_logging is called multiple times
    if logger.hasHandlers():
        logger.handlers.clear()
        
    logger.setLevel(logging.DEBUG)

    # 1. File Logger (Detailed DEBUG logs)
    file_formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)-8s [%(filename)s:%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Rotate at 5MB, keep 3 backup logs
    file_handler = RotatingFileHandler(
        LOG_FILE_PATH, 
        maxBytes=5 * 1024 * 1024, 
        backupCount=3,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    # 2. Rich Console Logger
    console_level = logging.DEBUG if verbose else logging.INFO
    rich_handler = RichHandler(
        level=console_level,
        rich_tracebacks=True,
        markup=True,
        show_path=False
    )
    
    # We want a simpler format for console as rich handles colors/times beautifully
    console_formatter = logging.Formatter("%(message)s")
    rich_handler.setFormatter(console_formatter)
    logger.addHandler(rich_handler)

    # Suppress verbose logs from external packages like urllib3
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)

    return logger
