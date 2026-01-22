from __future__ import annotations

import csv
import gzip
import json
from datetime import datetime, time as dt_time
from pathlib import Path
import requests
from loguru import logger
from utils.utilities import now_ist_str, write_json

def _is_file_fresh(file_path: str, force_flag: bool) -> bool:
    """Returns True if file exists and was modified AFTER today's 06:00 AM IST."""
    path = Path(file_path)
    if force_flag or not path.exists(): return False
    mtime = datetime.fromtimestamp(path.stat().st_mtime)
    cutoff_time = datetime.combine(datetime.now().date(), dt_time(6, 0, 0))
    # If it's currently before 6 AM, the file from yesterday is still "fresh"
    if datetime.now() < cutoff_time: return True
    return mtime > cutoff_time

def _download_file(url: str, out_path: str) -> None:
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    logger.info(f"⬇️ Downloading Instrument Master...")
    r = requests.get(url, stream=True, timeout=60)
    r.raise_for_status()
    with open(out_path, "wb") as f:
        for chunk in r.iter_content(chunk_size=1024*1024):
            if chunk: f.write(chunk)

def _load_master_json(gz_path: str) -> list[dict]:
    logger.info("📂 Parsing Master JSON...")
    with gzip.open(gz_path, "rt", encoding="utf-8") as f:
        data = json.loads(f.read())
        if isinstance(data, list): return data
        flattened = []
        for key, val in data.items():
            if isinstance(val, list): flattened.extend(val)
        return flattened

def _dt_from_ms(ms: int | None) -> str:
    if not ms: return ""
    return datetime.fromtimestamp(ms / 1000.0).strftime("%Y-%m-%d %H:%M:%S")

def build_option_index_master(universal_data: dict) -> None:
    cfg = universal_data["cfg"]
    paths = cfg["paths"]
    logic = cfg.get("logic", {})
    
    target_code = cfg["screener"]["underlying"].upper() # e.g. BANKNIFTY
    expiry_mode = logic.get("expiry_filter", "nearest") # e.g. nearest
    force_fetch = cfg["app"]["flags"].get("force_fetch_instruments", False)
    
    # 1. Download / Cache Check
    gz_path = paths["instrument_master_gz_path"]
    if not _is_file_fresh(gz_path, force_fetch):
        _download_file(cfg["instruments"]["master_url"], gz_path)
        universal_data["status"]["instruments"]["state"] = "REFRESHING"

    try:
        master = _load_master_json(gz_path)
    except Exception as e:
        logger.error(f"JSON Load Error: {e}")
        return

    # 2. CSV Generation (For UI Dropdown)
    unique_indices = {i.get("name") or i.get("trading_symbol") for i in master if i.get("segment") == "NSE_INDEX"}
    with open(paths["available_indices_csv_path"], "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([[x] for x in sorted(unique_indices) if x])

    # 3. Filter Options by Prefix
    logger.info(f"🔍 Filtering {target_code} options (Mode: {expiry_mode})...")
    
    raw_chain = []
    found_underlying_key = None
    prefix = target_code + " "
    
    for item in master:
        if item.get("segment") == "NSE_FO" and item.get("instrument_type") in ["CE", "PE"]:
            ts = item.get("trading_symbol", "").upper()
            if ts.startswith(prefix) or ts == target_code:
                # Capture the key to track the Spot Index later
                if not found_underlying_key: 
                    found_underlying_key = item.get("underlying_key")
                
                raw_chain.append({
                    "trading_symbol": ts,
                    "instrument_key": item.get("instrument_key"),
                    "strike_price": float(item.get("strike_price") or 0),
                    "option_type": item.get("instrument_type"),
                    "expiry": int(item.get("expiry") or 9999999999999),
                    "lot_size": item.get("lot_size"),
                    "ltp": 0.0, 
                    "oi": 0.0
                })

    if not raw_chain:
        logger.error(f"❌ No options found for {target_code}")
        return

    # 4. Apply Expiry Filter
    if expiry_mode == "nearest":
        min_expiry = min(item["expiry"] for item in raw_chain)
        logger.info(f"🗓️ Nearest Expiry Detected: {_dt_from_ms(min_expiry).split(' ')[0]}")
        raw_chain = [o for o in raw_chain if o["expiry"] == min_expiry]
    
    # Finalize Option Chain Map
    final_chain = {}
    for item in raw_chain:
        item["expiry_formatted_ist"] = _dt_from_ms(item["expiry"])
        final_chain[item["trading_symbol"]] = item

    # 5. Find Index (Spot) Details
    index_details = {"underlying_symbol": target_code, "ltp": 0.0, "close_price": 0.0}
    if found_underlying_key:
        for item in master:
            if item.get("instrument_key") == found_underlying_key:
                index_details.update({
                    "instrument_key": item.get("instrument_key"),
                    "upstox_name": item.get("name")
                })
                break
    
    # 6. Save and Update Universal Data
    final_struct = {
        "option_indexes": {
            target_code: {
                "index_details": index_details,
                "option_chain": final_chain
            }
        }
    }
    write_json(paths["options_master_json_path"], final_struct)
    
    universal_data["instruments"]["option_indexes"] = final_struct["option_indexes"]
    universal_data["status"]["instruments"]["state"] = "LOADED"
    universal_data["status"]["instruments"]["last_updated_ist"] = now_ist_str()
    
    logger.info(f"✅ Master Built. {len(final_chain)} Options Loaded.")
    del master # Memory Cleanup