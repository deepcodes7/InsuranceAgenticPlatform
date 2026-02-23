"""
Logging configuration for the application.

Use get_logger(__name__) in modules. Set LOG_LEVEL in env (DEBUG, INFO, WARNING, ERROR)
for detail. Every major step in the flow is logged; fraud prediction has detailed logs.

When LOG_FILE is set, logs are also written to a rotating file (size-based rotation;
when the file reaches LOG_FILE_MAX_BYTES it is archived and a new file is started).
"""

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

# Map string level names to logging constants
LOG_LEVEL_MAP = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
}

# Default log file path (relative to project root) when LOG_FILE is not set in env
DEFAULT_LOG_DIR = "logs"
DEFAULT_LOG_FILENAME = "app.log"


def setup_logging(level: Optional[int] = None) -> None:
    """
    Configure root logger: stdout and optionally a rotating file.

    - Level from LOG_LEVEL env (DEBUG, INFO, WARNING, ERROR).
    - If LOG_FILE is set (or default path is used), add RotatingFileHandler:
      when the file reaches LOG_FILE_MAX_BYTES it is renamed to .1, .2, ...
      and a new file is started; keep LOG_FILE_BACKUP_COUNT archived files.
    """
    try:
        from app.core.config import settings, PROJECT_ROOT
        level = level if level is not None else LOG_LEVEL_MAP.get(
            (settings.LOG_LEVEL or "INFO").upper(), logging.INFO
        )
        log_file = getattr(settings, "LOG_FILE", None) or ""
        max_bytes = getattr(settings, "LOG_FILE_MAX_BYTES", 10 * 1024 * 1024)
        backup_count = getattr(settings, "LOG_FILE_BACKUP_COUNT", 5)
    except Exception:
        level = level if level is not None else logging.INFO
        log_file = ""
        max_bytes = 10 * 1024 * 1024
        backup_count = 5
        PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(name)-28s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Avoid duplicate handlers on re-import
    if not root_logger.handlers:
        # Always log to stdout
        stdout_handler = logging.StreamHandler(sys.stdout)
        stdout_handler.setFormatter(formatter)
        root_logger.addHandler(stdout_handler)

        # Optional: rotating log file
        file_path = (log_file or "").strip()
        if not file_path:
            try:
                log_dir = PROJECT_ROOT / DEFAULT_LOG_DIR
                log_dir.mkdir(parents=True, exist_ok=True)
                file_path = str(log_dir / DEFAULT_LOG_FILENAME)
            except Exception:
                file_path = ""

        if file_path:
            try:
                path = Path(file_path)
                path.parent.mkdir(parents=True, exist_ok=True)
                file_handler = RotatingFileHandler(
                    filename=file_path,
                    maxBytes=max_bytes,
                    backupCount=backup_count,
                    encoding="utf-8",
                )
                file_handler.setFormatter(formatter)
                file_handler.setLevel(level)
                root_logger.addHandler(file_handler)
                root_logger.debug(
                    "Log file handler added path=%s maxBytes=%d backupCount=%d",
                    file_path,
                    max_bytes,
                    backup_count,
                )
            except Exception as e:
                root_logger.warning(
                    "Could not add log file handler path=%s error=%s",
                    file_path,
                    e,
                )

    # Quiet noisy third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Get a named logger (use __name__ from calling module)."""
    return logging.getLogger(name)
