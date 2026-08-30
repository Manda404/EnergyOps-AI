"""Loguru logging setup for the EnergyOps-AI backend."""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

from loguru import logger

if TYPE_CHECKING:
    from backend.app.core.settings import Settings


LOG_FORMAT = (
    "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level:<8} | "
    "{extra[component]} | {name}:{function}:{line} | {message} | context={extra}"
)


class StandardLoggingInterceptHandler(logging.Handler):
    """Forward standard library logging records to Loguru sinks."""

    def emit(self, record: logging.LogRecord) -> None:
        """Publish a standard logging record through Loguru."""
        try:
            level: str | int = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.bind(component=record.name).opt(depth=depth, exception=record.exc_info).log(
            level,
            record.getMessage(),
        )


def configure_logging(settings: Settings | str = "INFO") -> None:
    """Configure console and file logging for the EnergyOps-AI runtime."""
    level = settings if isinstance(settings, str) else settings.log_level
    log_file_path = (
        Path("logs/EnergyOps-AI.log") if isinstance(settings, str) else settings.log_file_path
    )
    rotation = "10 MB" if isinstance(settings, str) else settings.log_rotation
    retention = "14 days" if isinstance(settings, str) else settings.log_retention
    enqueue = True if isinstance(settings, str) else settings.log_enqueue

    log_file_path.parent.mkdir(parents=True, exist_ok=True)
    logger.remove()
    configured_logger = logger.bind(component="energyops-ai")
    logger.configure(extra={"component": "energyops-ai"})
    logger.add(sys.stdout, level=level, format=LOG_FORMAT, backtrace=False, diagnose=False)
    logger.add(
        log_file_path,
        level=level,
        format=LOG_FORMAT,
        rotation=rotation,
        retention=retention,
        enqueue=enqueue,
        encoding="utf-8",
        backtrace=False,
        diagnose=False,
    )

    logging.basicConfig(handlers=[StandardLoggingInterceptHandler()], level=level, force=True)
    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access", "fastapi"):
        standard_logger = logging.getLogger(logger_name)
        standard_logger.handlers = [StandardLoggingInterceptHandler()]
        standard_logger.propagate = False
    for logger_name in (
        "elastic_transport",
        "httpcore",
        "httpx",
        "sentence_transformers",
        "transformers",
        "urllib3",
    ):
        logging.getLogger(logger_name).setLevel(logging.WARNING)

    configured_logger.info(
        "Logger configured",
        log_file=str(log_file_path),
        level=level,
    )


def get_logger(**context: Any):
    """Return the Loguru logger bound with optional contextual fields."""
    return logger.bind(**context) if context else logger.bind(component="energyops-ai")
