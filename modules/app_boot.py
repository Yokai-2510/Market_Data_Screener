from __future__ import annotations

from pathlib import Path

import yaml
from loguru import logger

from modules.utils import ensure_dirs, setup_logger, safe_read_json


def load_config() -> dict:
    cfg_path = Path("config/config.yaml")
    if not cfg_path.exists():
        raise FileNotFoundError("Missing config/config.yaml")

    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    return cfg


def phase0_self_check() -> dict:
    """
    Basic boot diagnostics.
    No Upstox, no UI. Just confirms system sanity.
    """
    ensure_dirs()
    cfg = load_config()

    log_level = (cfg.get("app", {}) or {}).get("log_level", "INFO")
    setup_logger(log_level)

    logger.info("✅ Boot OK\n")
    logger.info(f"Loaded config/config.yaml\n")

    token = safe_read_json("data/token.json", default=None)
    if token:
        logger.info("Token cache exists: data/token.json\n")
    else:
        logger.info("No token cache found (expected in phase 0)\n")

    return {"ok": True, "config_loaded": True}
