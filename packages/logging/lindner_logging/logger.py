"""
Structured JSON logging.

Outputs Cloud Logging-compatible JSON when LOG_FORMAT=json (default).
Falls back to human-readable text in local development.

Usage:
    from lindner_logging import get_logger
    logger = get_logger(__name__)
    logger.info("Crawl started", extra={"source_id": "abc", "run_id": "xyz"})
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Any

from pythonjsonlogger import jsonlogger


class CloudLoggingFormatter(jsonlogger.JsonFormatter):
    """
    Formats log records as Cloud Logging structured JSON.

    Maps Python log fields to Cloud Logging severity labels and
    adds the 'logging.googleapis.com/sourceLocation' field.
    """

    SEVERITY_MAP = {
        "DEBUG": "DEBUG",
        "INFO": "INFO",
        "WARNING": "WARNING",
        "ERROR": "ERROR",
        "CRITICAL": "CRITICAL",
    }

    def add_fields(
        self, log_record: dict[str, Any], record: logging.LogRecord, message_dict: dict[str, Any]
    ) -> None:
        super().add_fields(log_record, record, message_dict)

        # Map to Cloud Logging severity
        log_record["severity"] = self.SEVERITY_MAP.get(record.levelname, "DEFAULT")

        # Remove duplicate 'levelname'
        log_record.pop("levelname", None)

        # Add source location for Cloud Logging
        log_record["logging.googleapis.com/sourceLocation"] = {
            "file": record.pathname,
            "line": record.lineno,
            "function": record.funcName,
        }

        # Add service context
        log_record["serviceContext"] = {
            "service": os.environ.get("K_SERVICE", "local"),
            "version": os.environ.get("K_REVISION", "dev"),
        }


class TextFormatter(logging.Formatter):
    """Human-readable formatter for local development."""

    GREY = "\x1b[38;21m"
    BLUE = "\x1b[34m"
    YELLOW = "\x1b[33m"
    RED = "\x1b[31m"
    BOLD_RED = "\x1b[31;1m"
    RESET = "\x1b[0m"

    LEVEL_COLORS = {
        logging.DEBUG: GREY,
        logging.INFO: BLUE,
        logging.WARNING: YELLOW,
        logging.ERROR: RED,
        logging.CRITICAL: BOLD_RED,
    }

    def format(self, record: logging.LogRecord) -> str:
        color = self.LEVEL_COLORS.get(record.levelno, self.RESET)
        level = f"{color}{record.levelname:<8}{self.RESET}"
        name = f"\x1b[36m{record.name}\x1b[0m"
        message = super().format(record)
        return f"{level} {name} | {message}"


def configure_logging(
    level: str = "INFO",
    fmt: str = "json",
) -> None:
    """
    Configure root logger. Call once at application startup.

    Args:
        level: Logging level string (DEBUG, INFO, WARNING, ERROR)
        fmt: Output format - "json" for Cloud Logging, "text" for dev
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(level.upper())

    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level.upper())

    if fmt == "json":
        formatter = CloudLoggingFormatter(
            fmt="%(asctime)s %(name)s %(levelname)s %(message)s"
        )
    else:
        formatter = TextFormatter(
            fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
            datefmt="%H:%M:%S",
        )

    handler.setFormatter(formatter)
    root_logger.addHandler(handler)

    # Silence noisy libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("google.auth").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger instance.

    The logger inherits configuration from the root logger set up
    by configure_logging().
    """
    return logging.getLogger(name)
