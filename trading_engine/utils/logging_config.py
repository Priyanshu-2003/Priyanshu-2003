import logging
import logging.handlers
import sys
from typing import Dict, Any
from pythonjsonlogger import jsonlogger

class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """
    Custom JSON log formatter to add extra fields.
    """
    def add_fields(self, log_record, record, message_dict):
        super(CustomJsonFormatter, self).add_fields(log_record, record, message_dict)
        log_record['name'] = record.name
        log_record['level'] = record.levelname

def setup_logging(config: Dict[str, Any]):
    """
    Configures the logging system for the application.

    This function sets up two handlers:
    1. A console handler for simple, human-readable output during development.
    2. A timed rotating file handler that writes structured JSON logs,
       which is ideal for production environments and log analysis tools.

    Args:
        config: A dictionary with logging parameters, typically from the
                main config file. Expected keys: 'level', 'file', 'format'.
    """
    log_level = config.get('level', 'INFO').upper()
    log_format_type = config.get('format', 'json').lower()
    log_file = config.get('file', 'logs/trading_engine.log')

    # Get the root logger and remove existing handlers
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Avoid duplicate logs by clearing existing handlers
    if root_logger.hasHandlers():
        root_logger.handlers.clear()

    # --- Setup Console Handler ---
    console_handler = logging.StreamHandler(sys.stdout)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)

    # --- Setup File Handler (JSON or Text) ---
    # Use a timed rotating handler to prevent log files from growing infinitely
    # Rotates daily, keeps backups for 14 days
    file_handler = logging.handlers.TimedRotatingFileHandler(
        log_file, when='midnight', interval=1, backupCount=14
    )

    if log_format_type == 'json':
        # Use our custom JSON formatter
        file_formatter = CustomJsonFormatter(
            '%(asctime)s %(name)s %(levelname)s %(message)s'
        )
    else: # Fallback to standard text format
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )

    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)

    logging.info(f"Logging configured: Level={log_level}, Format={log_format_type}, File={log_file}")
