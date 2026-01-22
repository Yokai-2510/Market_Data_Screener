from __future__ import annotations

import time
import gspread
from datetime import datetime
from loguru import logger
from gspread.utils import rowcol_to_a1
from utils.utilities import now_ist_str

# --- CONFIGURATION ---
SHEET_DASHBOARD = "Dashboard"
SHEET_CHAIN = "Option Chain"

COLS_CHAIN = [
    "Instrument Key", "Strike", "Option Type", "Expiry", 
    "OI (previous)", "OI (current)", "OI (last)", "OI (change)", 
    "LTP", "Volume", "IV", "Delta", "Theta", "Gamma", "Vega"
]

class GoogleSheetsWriter:
    def __init__(self, universal_data: dict):
        self.ud = universal_data
        self.cfg = universal_data["cfg"]
        self.creds = universal_data["creds"]["google_sheets"]
        self.status = universal_data["status"]["sheets"]
        self.start_time = datetime.now()
        
        self.client = None
        self.sh_dashboard = None
        self.sh_chain = None
        self.previous_oi_map = {} 

    def connect(self) -> bool:
        try:
            self.client = gspread.service_account_from_dict(self.creds)
            sheet_name = self.cfg["output"]["google_sheets"]["spreadsheet_name"]
            spreadsheet = self.client.open(sheet_name)

            try:
                self.sh_dashboard = spreadsheet.worksheet(SHEET_DASHBOARD)
            except gspread.WorksheetNotFound:
                self.sh_dashboard = spreadsheet.add_worksheet(title=SHEET_DASHBOARD, rows=30, cols=10)
            
            self._init_dashboard_layout()

            try:
                self.sh_chain = spreadsheet.worksheet(SHEET_CHAIN)
            except gspread.WorksheetNotFound:
                self.sh_chain = spreadsheet.add_worksheet(title=SHEET_CHAIN, rows=2000, cols=20)
            
            self.sh_chain.freeze(rows=1)
            return True
        except Exception as e:
            logger.error(f"Sheets Connection Error: {e}")
            return False

    def _init_dashboard_layout(self):
        self.sh_dashboard.clear()
        grid = [
            ["MARKET INFO", "", "", "SYSTEM STATUS", "", "", "TRIGGERS & AUTH", ""],
            ["Underlying", "-", "", "WS Status", "INIT", "", "Start Flag", "TRUE"],
            ["Spot Price", "0.0", "", "Ticks / Sec", "0", "", "App Mode", "LIVE"],
            ["Market Time", "-", "", "Last Tick", "-", "", "Start Time", self.start_time.strftime("%H:%M:%S")],
            ["ATM Strike", "-", "", "Subscribed", "0", "", "Auth Token", "CHECKING"],
            ["Nearest Expiry", "-", "", "Last Sync", "-", "", "Valid Until", "-"],
            ["Total Contracts", "0", "", "App Uptime", "00:00:00", "", "Error Count", "0"],
            ["Strike Step", "0", "", "", "", "", "", ""]
        ]
        self.sh_dashboard.update(range_name="A1", values=grid)

    def _prepare_data(self, target_index: str) -> tuple[list, list]:
        try:
            data = self.ud["instruments"]["option_indexes"][target_index]
            idx = data["index_details"]
            chain = data["option_chain"]
            
            # Market Logic
            spot = idx.get("ltp") or idx.get("close_price", 0.0)
            ltt_raw = idx.get("ltt")
            market_time = datetime.fromtimestamp(int(ltt_raw)/1000).strftime("%H:%M:%S") if ltt_raw else "WAITING"
            
            # Step & ATM
            strikes = sorted(list(set(float(d["strike_price"]) for d in chain.values())))
            step = min([strikes[i+1] - strikes[i] for i in range(len(strikes)-1)]) if len(strikes) > 1 else 0
            atm = round(spot / step) * step if step > 0 else 0
            
            sorted_exp = sorted([d.get("expiry_formatted_ist") for d in chain.values() if d.get("expiry_formatted_ist")])
            nearest_expiry = sorted_exp[0].split(" ")[0] if sorted_exp else "-"

            # Build Dashboard Updates
            dash_updates = [
                {'range': 'B2', 'values': [[target_index]]},
                {'range': 'B3', 'values': [[spot]]},
                {'range': 'B4', 'values': [[market_time]]},
                {'range': 'B5', 'values': [[atm]]},
                {'range': 'B6', 'values': [[nearest_expiry]]},
                {'range': 'B7', 'values': [[len(chain)]]},
                {'range': 'B8', 'values': [[step]]},
                {'range': 'E2', 'values': [[self.ud["status"]["ws"].get("state", "IDLE")]]},
                {'range': 'E3', 'values': [[self.ud["status"]["ws"].get("ticks_sec", 0)]]},
                {'range': 'E4', 'values': [[self.ud["status"]["ws"].get("last_tick_ist", "-").split(" ")[-1]]]},
                {'range': 'E5', 'values': [[len(chain) + 1]]},
                {'range': 'E6', 'values': [[datetime.now().strftime("%H:%M:%S")]]},
                {'range': 'E7', 'values': [[str(datetime.now() - self.start_time).split('.')[0]]]},
                {'range': 'H5', 'values': [[self.ud["status"]["auth"].get("state", "OK")]]},
                {'range': 'H6', 'values': [[self.ud["auth"].get("valid_until_ist", "-")]]},
                {'range': 'H7', 'values': [[len(self.ud["logs"]["errors"])]]}
            ]

            # Chain Rows
            sorted_keys = sorted(chain.keys(), key=lambda x: (int(chain[x].get("expiry", 0)), float(chain[x].get("strike_price", 0)), chain[x].get("option_type", "")))
            chain_rows = []
            for symbol in sorted_keys:
                node = chain[symbol]
                key = node.get("instrument_key")
                curr_oi = node.get("oi", 0)
                if key not in self.previous_oi_map: self.previous_oi_map[key] = curr_oi
                prev_oi = self.previous_oi_map[key]
                chain_rows.append([
                    key, node.get("strike_price"), node.get("option_type"), node.get("expiry_formatted_ist"),
                    prev_oi, curr_oi, 0, curr_oi - prev_oi,
                    node.get("ltp", 0), node.get("volume", 0), node.get("iv", 0),
                    node.get("delta", 0), node.get("theta", 0), node.get("gamma", 0), node.get("vega", 0)
                ])
            return dash_updates, chain_rows
        except Exception: return [], []

    def run_loop(self):
        interval = self.cfg["performance"].get("sheets_update_interval_sec", 1.5)
        logger.info(f"📊 Sheets Writer: Interval set to {interval}s")
        while True:
            if not self.client and not self.connect():
                time.sleep(5); continue
            try:
                target = self.cfg["screener"]["underlying"]
                with self.ud["sys"]["lock"]:
                    dash_up, chain_rows = self._prepare_data(target)

                if chain_rows:
                    self.sh_dashboard.batch_update(dash_up)
                    full_table = [COLS_CHAIN] + chain_rows
                    end_col = chr(ord('A') + len(COLS_CHAIN) - 1)
                    self.sh_chain.update(range_name=f'A1:{end_col}{len(full_table)}', values=full_table)
                    self.status["last_flush_ist"] = now_ist_str()
                time.sleep(interval)
            except Exception:
                self.client = None; time.sleep(5)

    def start(self):
        import threading
        threading.Thread(target=self.run_loop, daemon=True, name="SheetsWriter").start()

def start_sheets_writer(universal_data: dict) -> None:
    GoogleSheetsWriter(universal_data).start()