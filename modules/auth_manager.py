from __future__ import annotations

import time
from datetime import datetime, timedelta, time as dt_time
from urllib.parse import parse_qs, urlparse, quote

import pyotp
import requests
from loguru import logger
from playwright.sync_api import sync_playwright

from utils.utilities import safe_read_json, write_json, now_ist_str


# -----------------------------
# Token Cache Logic
# -----------------------------
def _compute_valid_until_ist(reset_time_ist: str) -> datetime:
    """Calculates the exact datetime of the next reset (e.g., tomorrow 03:30 AM)."""
    hh, mm = reset_time_ist.split(":")
    reset_t = dt_time(int(hh), int(mm), 0)

    now = datetime.now()
    today_reset = datetime.combine(now.date(), reset_t)
    
    # If we are past today's reset time, the token is valid until tomorrow's reset
    # If we are before today's reset time, the token is valid until today's reset
    if now < today_reset:
        return today_reset
    else:
        return today_reset + timedelta(days=1)


def _token_cache_valid(cache: dict) -> bool:
    if not cache or "access_token" not in cache:
        return False

    v = cache.get("valid_until_ist")
    if not v:
        return False

    try:
        valid_until = datetime.strptime(v, "%Y-%m-%d %H:%M:%S")
        return datetime.now() < valid_until
    except Exception:
        return False


# -----------------------------
# Playwright Login Automation
# -----------------------------
def _fetch_auth_code(creds: dict, headless: bool) -> str:
    api_key = creds["API_KEY"]
    rurl = creds["RURL"]
    
    rurl_encoded = quote(rurl, safe="")
    auth_url = (
        f"https://api-v2.upstox.com/login/authorization/dialog"
        f"?response_type=code&client_id={api_key}&redirect_uri={rurl_encoded}"
    )

    auth_code = None

    def handle_request(request):
        nonlocal auth_code
        if auth_code is None and rurl in request.url and "code=" in request.url:
            auth_code = parse_qs(urlparse(request.url).query).get("code", [None])[0]

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=headless,
            args=["--disable-web-security", "--no-sandbox"],
        )
        ctx = browser.new_context(ignore_https_errors=True)
        page = ctx.new_page()
        page.on("request", handle_request)

        logger.info("Navigating to Upstox Login...")
        page.goto(auth_url, wait_until="networkidle", timeout=60_000)

        # 1. Mobile
        page.locator("#mobileNum").fill(creds["MOBILE_NO"])
        page.get_by_role("button", name="Get OTP").click()
        page.wait_for_selector("#otpNum", state="visible", timeout=30_000)
        
        # 2. OTP
        otp = pyotp.TOTP(creds["TOTP_KEY"]).now()
        page.locator("#otpNum").fill(otp)
        page.get_by_role("button", name="Continue").click()

        # 3. PIN
        page.wait_for_selector("input[type='password']", state="visible", timeout=30_000)
        page.get_by_label("Enter 6-digit PIN").fill(creds["PIN"])
        page.get_by_role("button", name="Continue").click()

        # 4. Wait for redirect
        page.wait_for_timeout(5000)

        # Fallback if request handler missed it
        if auth_code is None and rurl in page.url and "code=" in page.url:
            auth_code = parse_qs(urlparse(page.url).query).get("code", [None])[0]

        ctx.close()
        browser.close()

    if not auth_code:
        raise RuntimeError("Auth failed: Could not capture authorization code via Playwright.")

    return auth_code


# -----------------------------
# Main Auth Orchestrator
# -----------------------------
def initiate_upstox_auth(universal_data: dict) -> None:
    """
    Populates universal_data["auth"] with access_token.
    """
    cfg = universal_data["cfg"]
    creds = universal_data["creds"]["upstox"]
    
    reset_time_ist = cfg["auth"]["token_reset_time_ist"]
    token_cache_path = cfg["paths"]["token_cache_path"]
    
    # Flags
    force_auth = cfg["app"]["flags"].get("force_fetch_auth", False)
    headless = cfg["auth"].get("headless", True)

    universal_data["status"]["auth"]["state"] = "FETCHING"
    universal_data["logs"]["auth"].append(f"[{now_ist_str()}] Auth: Process started")

    # 1. Check Cache
    cache = safe_read_json(token_cache_path, default={})
    
    if not force_auth and _token_cache_valid(cache):
        # USE CACHE
        universal_data["auth"]["access_token"] = cache["access_token"]
        universal_data["auth"]["created_at_ist"] = cache.get("created_at_ist")
        universal_data["auth"]["valid_until_ist"] = cache.get("valid_until_ist")

        universal_data["status"]["auth"]["state"] = "OK"
        universal_data["status"]["auth"]["valid_until_ist"] = cache.get("valid_until_ist", "")
        universal_data["status"]["auth"]["last_login_ist"] = cache.get("created_at_ist", "")
        
        msg = "✅ Auth: Using valid cached token"
        universal_data["logs"]["auth"].append(f"[{now_ist_str()}] {msg}")
        logger.info(f"{msg}\n")
        return

    # 2. Perform Login
    logger.info("🔑 Token expired or forced. Logging in...")
    universal_data["logs"]["auth"].append(f"[{now_ist_str()}] Auth: Fetching new token (Playwright)")

    try:
        auth_code = _fetch_auth_code(creds, headless)
        
        # 3. Exchange Code for Token
        token_url = "https://api-v2.upstox.com/login/authorization/token"
        headers = {
            "accept": "application/json",
            "Api-Version": "2.0",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        payload = {
            "code": auth_code,
            "client_id": creds["API_KEY"],
            "client_secret": creds["SECRET_KEY"],
            "redirect_uri": creds["RURL"],
            "grant_type": "authorization_code",
        }

        r = requests.post(token_url, headers=headers, data=payload, timeout=30)
        r.raise_for_status()
        
        token = r.json().get("access_token")
        if not token:
            raise RuntimeError("API response missing access_token")

        # 4. Save Cache
        valid_until = _compute_valid_until_ist(reset_time_ist)
        new_cache = {
            "access_token": token,
            "created_at_ist": now_ist_str(),
            "valid_until_ist": valid_until.strftime("%Y-%m-%d %H:%M:%S")
        }
        write_json(token_cache_path, new_cache)

        # 5. Update Universal Data
        universal_data["auth"]["access_token"] = token
        universal_data["auth"]["created_at_ist"] = new_cache["created_at_ist"]
        universal_data["auth"]["valid_until_ist"] = new_cache["valid_until_ist"]

        universal_data["status"]["auth"]["state"] = "OK"
        universal_data["status"]["auth"]["valid_until_ist"] = new_cache["valid_until_ist"]
        universal_data["status"]["auth"]["last_login_ist"] = new_cache["created_at_ist"]

        logger.info("✅ Auth: New token acquired and cached.\n")
        universal_data["logs"]["auth"].append(f"[{now_ist_str()}] Auth: Success")

    except Exception as e:
        universal_data["status"]["auth"]["state"] = "FAILED"
        err_msg = f"Auth Error: {str(e)}"
        universal_data["logs"]["errors"].append(f"[{now_ist_str()}] {err_msg}")
        logger.error(err_msg)
        raise e