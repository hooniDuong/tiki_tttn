"""Logging utility for the TIKI analytics system."""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional

from config.settings import settings


def get_logger(name: str, log_file: Optional[Path] = None) -> logging.Logger:
    """Creates or retrieves a logger with standardized formatting."""
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    level = getattr(logging, settings.log_level, logging.INFO)
    logger.setLevel(level)

    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)
    logger.addHandler(console_handler)

    # File handler
    target_file = log_file or settings.log_file
    target_file.parent.mkdir(parents=True, exist_ok=True)
    try:
        file_handler = logging.FileHandler(target_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        file_handler.setLevel(level)
        logger.addHandler(file_handler)
    except Exception as e:
        print(f"Warning: Failed to set up file logger at {target_file}: {e}")

    logger.propagate = False
    return logger
