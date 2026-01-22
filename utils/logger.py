from __future__ import annotations

from pathlib import Path
from loguru import logger


def setup_logger(log_level: str = "INFO") -> None:
    Path("data").mkdir(exist_ok=True)

    logger.remove()

    # file
    logger.add(
        "data/logs.txt",
        level=log_level.upper(),
        rotation="5 MB",
        retention="10 days",
        compression="zip",
        enqueue=True,
        backtrace=False,
        diagnose=False,
    )

    # console
    logger.add(lambda msg: print(msg, end=""), level=log_level.upper())
