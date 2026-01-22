from __future__ import annotations
from threading import RLock
from utils.utilities import now_ist_str, read_json

def _require(d: dict, key_path: str):
    cur = d
    for k in key_path.split("."):
        if not isinstance(cur, dict) or k not in cur:
            raise KeyError(f"Missing required key: {key_path}")
        cur = cur[k]
    return cur

def initialize_universal_data() -> dict:
    """Creates the universal dict and validates configs."""
    # 1) Base structure
    ud = {
        "cfg": {},
        "creds": {},
        "status": {
            "system": {"state": "IDLE", "uptime_sec": 0, "started_at_ist": now_ist_str()},
            "auth": {"state": "IDLE", "valid_until_ist": "", "last_login_ist": ""},
            "instruments": {"state": "IDLE", "last_updated_ist": ""},
            "ws": {"state": "IDLE", "ticks_sec": 0, "last_tick_ist": "", "subscribed_count": 0},
            "sheets": {"state": "IDLE", "queued_rows": 0, "last_flush_ist": ""},
        },
        "logs": {
            "system": [], "auth": [], "ws": [], "sheets": [], "instruments": [], "errors": [],
        },
        "auth": {"access_token": None, "created_at_ist": None, "valid_until_ist": None},
        "instruments": {"option_indexes": {}, "source_file": None},
        "ws": {"status": "IDLE", "subscribed_keys": []},
        "store": {},
        "output": {"sheets": {"enabled": False}},
        "sys": {"lock": RLock()},
    }

    # 2) Load
    settings = read_json("configs/settings.json")
    creds_path = _require(settings, "paths.credentials_path")
    credentials = read_json(creds_path)

    # 3) Validation (Settings)
    _require(settings, "app.name")
    _require(settings, "auth.token_reset_time_ist")
    _require(settings, "paths.token_cache_path")
    _require(settings, "screener.underlying")
    _require(settings, "output.google_sheets.enabled")

    # 4) Validation (Creds)
    _require(credentials, "upstox.API_KEY")
    _require(credentials, "google_sheets.client_email")

    ud["cfg"] = settings
    ud["creds"] = credentials

    return ud