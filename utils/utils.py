from __future__ import annotations

import json
import os
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

from loguru import logger


IST = ZoneInfo("Asia/Kolkata")


def project_root() -> Path:
    # main.py is at root, so cwd should be root when running
    return Path.cwd()


def ensure_dirs() -> None:
    for d in ("config", "modules", "UI", "data"):
        Path(d).mkdir(parents=True, exist_ok=True)


def setup_logger(log_level: str = "INFO") -> None:
    Path("data").mkdir(exist_ok=True)

    logger.remove()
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
    logger.add(lambda msg: print(msg, end=""), level=log_level.upper())


def now_ist_str() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def safe_read_json(path: str, default):
    p = Path(path)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def safe_write_json(path: str, data) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def env_get(key: str, default: str | None = None) -> str | None:
    val = os.getenv(key)
    return val if val is not None else default
