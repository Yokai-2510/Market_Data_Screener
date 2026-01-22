from __future__ import annotations

from utils.utilities import read_json


def _require(d: dict, key_path: str):
    cur = d
    for k in key_path.split("."):
        if not isinstance(cur, dict) or k not in cur:
            raise KeyError(f"Missing required key: {key_path}")
        cur = cur[k]
    return cur


def load_registry(universal_data: dict) -> dict:
    settings = read_json("configs/settings.json")

    creds_path = _require(settings, "paths.credentials_path")
    credentials = read_json(creds_path)

    # minimal settings validation
    _require(settings, "app.name")
    _require(settings, "app.mode")
    _require(settings, "app.log_level")
    _require(settings, "auth.token_reset_time_ist")
    _require(settings, "screener.underlying")
    _require(settings, "output.primary")
    _require(settings, "output.google_sheets.enabled")

    # minimal credentials validation
    _require(credentials, "upstox.API_KEY")
    _require(credentials, "upstox.SECRET_KEY")
    _require(credentials, "upstox.RURL")
    _require(credentials, "upstox.TOTP_KEY")
    _require(credentials, "upstox.MOBILE_NO")
    _require(credentials, "upstox.PIN")

    _require(credentials, "google_sheets.type")
    _require(credentials, "google_sheets.client_email")
    _require(credentials, "google_sheets.private_key")

    universal_data["cfg"] = settings
    universal_data["creds"] = credentials

    return universal_data
