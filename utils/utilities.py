from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime


def now_ist_str() -> str:
    # Assuming system timezone is set to IST, or simple local time
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ensure_dirs() -> None:
    Path("configs").mkdir(exist_ok=True)
    Path("data").mkdir(exist_ok=True)
    Path("docs").mkdir(exist_ok=True)
    Path("utils").mkdir(exist_ok=True)
    Path("modules").mkdir(exist_ok=True)
    Path("UI").mkdir(exist_ok=True)


def read_json(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Missing file: {path}")
    return json.loads(p.read_text(encoding="utf-8"))


def safe_read_json(path: str, default=None):
    p = Path(path)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: str, data: dict) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# Alias safe_write_json to write_json for module compatibility
def safe_write_json(path: str, data: dict) -> None:
    write_json(path, data)