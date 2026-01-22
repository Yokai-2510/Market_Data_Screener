import time
import sys
from utils.universal_data import initialize_universal_data
from utils.app_boot import boot
from modules.auth_manager import initiate_upstox_auth
from modules.instrument_master import build_option_index_master
from modules.websocket_data import start_websocket_service
from modules.sheets_writer import start_sheets_writer

"""
SYSTEM FLOW (HIGH LEVEL)

Phase 0: Startup
  - Initialize universal_data (single shared registry)
  - Boot checks + logger init + folders

Phase 1: Registry Load
  - Load configs/settings.json + credentials.json
  - Validate required keys

Phase 2: Authentication
  - Auto-login via Playwright + TOTP + PIN
  - Fetch Upstox access token
  - Cache token in data/token.json

Phase 3: Instruments
  - Download Upstox instrument master
  - Build option index registry (NIFTY/BANKNIFTY) based on Config
  - Generate data/options_index_master.json & CSV for UI

Phase 4: Market Data WebSocket
  - Initialize Reactive WebSocket Manager
  - Monitor 'screener.underlying' config for changes
  - Auto-subscribe/unsubscribe
  - Feed normalization into universal_data

Phase 5: Google Sheets Output
  - Connect to Google Drive API
  - Batch write live Option Chain to 'Complete Option Data'
  - Handle custom OI Change logic

Phase 6: UI (Coming Soon)
  - Launch CTk dashboard
"""

def main() -> None:

    print("\n=== SYSTEM STARTUP ===\n")

    # ---------------------------
    # Phase 0 & 1: Boot & Registry
    # ---------------------------
    universal_data = initialize_universal_data()
    boot(universal_data)

    # ---------------------------
    # Phase 2: Authentication
    # ---------------------------
    try:
        initiate_upstox_auth(universal_data)
    except Exception as e:
        print(f"CRITICAL: Auth failed. Exiting. {e}")
        sys.exit(1)

    # ---------------------------
    # Phase 3: Instruments
    # ---------------------------
    build_option_index_master(universal_data)

    # ---------------------------
    # Phase 4: Market Data WebSocket
    # ---------------------------
    start_websocket_service(universal_data)

    # ---------------------------
    # Phase 5: Google Sheets Output
    # ---------------------------
    start_sheets_writer(universal_data)

    # ---------------------------
    # Phase 6: UI Placeholder
    # ---------------------------
    # launch_gui(universal_data)


    # --- BACKEND KEEP-ALIVE LOOP ---
    print("\n=== BACKEND RUNNING (Press Ctrl+C to stop) ===\n")
    try:
        while True:
            # 1. WebSocket Status
            ws_status = universal_data["status"]["ws"]
            ws_state = ws_status.get("state", "UNKNOWN")
            ticks = ws_status.get("ticks_sec", 0)
            
            # 2. Sheets Status
            sh_status = universal_data["status"]["sheets"]
            sh_state = sh_status.get("state", "UNKNOWN")
            last_flush = sh_status.get("last_flush_ist", "Never")

            # 3. Print Heartbeat
            print(
                f"WS: {ws_state} ({ticks} tps) | "
                f"Sheets: {sh_state} (Last Write: {last_flush})"
            )
            
            # Reset tick counter for metrics
            ws_status["ticks_sec"] = 0 
            
            time.sleep(5)
            
    except KeyboardInterrupt:
        print("\n=== SHUTTING DOWN ===")
        print("Goodbye.")
        sys.exit(0)


if __name__ == "__main__":
    main()