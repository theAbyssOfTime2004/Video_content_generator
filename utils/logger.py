"""
Logging configuration using Loguru
Provides structured logging with rotation, compression, and multiple outputs
"""
import sys
import os
from pathlib import Path
from loguru import logger
from config import settings, Constants


def setup_logging():
    """Configure application-wide logging"""

    # Remove default handler
    logger.remove()

    # Create logs directory if it doesn't exist
    log_dir = Path(Constants.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)

    # Console handler with colors
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.log_level if settings else "INFO",
        colorize=True,
    )

    # File handler with rotation
    log_file_path = settings.log_file_path if settings else "logs/app.log"
    logger.add(
        log_file_path,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=settings.log_level if settings else "INFO",
        rotation="500 MB",  # Rotate when file reaches 500MB
        retention="30 days",  # Keep logs for 30 days
        compression="zip",  # Compress rotated logs
        serialize=settings.log_format == "json" if settings else False,
    )

    # Error file handler (errors only)
    logger.add(
        "logs/errors.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="ERROR",
        rotation="100 MB",
        retention="90 days",
        compression="zip",
        backtrace=True,
        diagnose=True,
    )

    logger.info("Logging configured successfully")
    return logger


def get_logger(name: str):
    """Get a logger instance with a specific name

    Args:
        name: Logger name (usually __name__)

    Returns:
        Configured logger instance
    """
    return logger.bind(name=name)


# Setup logging on module import
setup_logging()


__all__ = ["get_logger", "setup_logging", "logger"]
