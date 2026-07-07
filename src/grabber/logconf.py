"""Logging setup for the grabber CLI: Moscow-TZ timestamps + rotating file log.

NFR-5: every fetch logs which backend was used (for doctor calibration). The
`grabber` logger is configured here once, at CLI start; library modules just
call `logging.getLogger("grabber")` and never configure handlers themselves.
"""

import logging
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from zoneinfo import ZoneInfo

_MOSCOW = ZoneInfo("Europe/Moscow")
_LOG_DIR = Path(__file__).resolve().parents[2] / "logs"
_FMT = "%(asctime)s %(levelname)s %(name)s %(message)s"


class _MoscowFormatter(logging.Formatter):
    """Formatter that renders timestamps in Europe/Moscow, not local/UTC."""

    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None) -> str:
        moment = datetime.fromtimestamp(record.created, tz=_MOSCOW)
        return moment.strftime(datefmt or "%Y-%m-%d %H:%M:%S %z")


def setup_logging(verbose: bool = False) -> logging.Logger:
    """Configure and return the shared `grabber` logger (idempotent)."""
    logger = logging.getLogger("grabber")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)

    if logger.handlers:  # already configured this process
        return logger

    _LOG_DIR.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        _LOG_DIR / "grabber.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(_MoscowFormatter(_FMT))
    logger.addHandler(file_handler)

    # Console goes to stderr so stdout stays clean for piped Markdown/JSON.
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.DEBUG if verbose else logging.WARNING)
    stream_handler.setFormatter(_MoscowFormatter(_FMT))
    logger.addHandler(stream_handler)

    logger.propagate = False
    return logger
