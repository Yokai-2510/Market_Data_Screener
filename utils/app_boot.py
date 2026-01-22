from __future__ import annotations

from pathlib import Path
from loguru import logger

from utils.utilities import ensure_dirs, safe_read_json
from utils.logger import setup_logger


def boot(universal_data: dict) -> None:
    ensure_dirs()

    cfg = universal_data.get("cfg", {}) or {}
    log_level = (cfg.get("app", {}) or {}).get("log_level", "INFO")
    setup_logger(log_level)

    logger.info("✅ Boot OK\n")

    creds_path = (cfg.get("paths", {}) or {}).get("credentials_path", "")
    if creds_path and Path(creds_path).exists():
        logger.info(f"Credentials file exists: {creds_path}\n")
    else:
        logger.warning(f"Missing credentials file: {creds_path}\n")

    token_cache_path = (cfg.get("paths", {}) or {}).get("token_cache_path", "data/token.json")
    token = safe_read_json(token_cache_path, default=None)

    if token:
        logger.info(f"Token cache exists: {token_cache_path}\n")
    else:
        logger.info("No token cache found\n")

    universal_data["status"]["system"]["state"] = "RUNNING"
