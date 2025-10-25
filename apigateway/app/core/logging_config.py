"""
Structured logging configuration using loguru.
Supports JSON and text formats for production and development.
"""
import sys
import json
from loguru import logger
from typing import Any, Dict
from datetime import datetime


def json_sink(message):
    """Custom sink for JSON formatted logs."""
    record = message.record
    
    log_data = {
        "timestamp": record["time"].isoformat(),
        "level": record["level"].name,
        "message": record["message"],
        "logger": record["name"],
        "function": record["function"],
        "line": record["line"],
    }
    
    # Add extra fields (excluding internal 'extra' key)
    if record.get("extra"):
        for key, value in record["extra"].items():
            if key != "extra":  # Avoid nested 'extra' key
                log_data[key] = value
    
    # Add exception info if present
    if record.get("exception"):
        log_data["exception"] = {
            "type": record["exception"].type.__name__,
            "value": str(record["exception"].value),
        }
    
    print(json.dumps(log_data), file=sys.stdout, flush=True)


def configure_logging(log_level: str = "INFO", log_format: str = "json") -> None:
    """
    Configure application logging.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Format type ("json" or "text")
    """
    # Remove default handler
    logger.remove()
    
    if log_format == "json":
        # JSON structured logging for production
        logger.add(
            json_sink,
            level=log_level,
            format="{message}",  # Raw message, formatting done in sink
        )
    else:
        # Human-readable logging for development
        logger.add(
            sys.stdout,
            format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
                   "<level>{level: <8}</level> | "
                   "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                   "<level>{message}</level> | "
                   "{extra}",
            level=log_level,
            colorize=True,
        )
    
    logger.info(f"Logging configured: level={log_level}, format={log_format}")


def get_logger():
    """Get the configured logger instance."""
    return logger
