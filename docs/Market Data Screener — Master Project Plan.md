
**Version:** 2.0  
**Status:** In Progress  
**Architecture:** Modular / Config-Driven / Hybrid (Python Client + Google Sheets Cloud)

---

## Phase 0: System Foundation & Configuration
**Objective:** Establish the directory structure, global state management, and configuration loading.

- [x] **Repository Setup**
    - [x] Define root folder structure (`configs/`, `data/`, `utils/`, `modules/`, `UI/`).
    - [x] Create `.gitignore` and `requirements.txt`.
    - [x] Initialize Git repository.

- [x] **Utilities & State Management**
    - [x] `utils/universal_data.py`: Create the central state registry (`universal_data`).
    - [x] `utils/logger.py`: Implement tagged logging (File + Console).
    - [x] `utils/utilities.py`: Add helpers for JSON I/O, Directory safety, and IST Timestamps.
    - [x] `utils/app_boot.py`: Boot sequence and diagnostics.

- [x] **Configuration Loader**
    - [x] `configs/settings.json`: Define app behavior (Screener target, API limits, Paths).
    - [x] `configs/credentials.json`: Secure storage for Upstox & Google Sheets API keys.
    - [x] `utils/config_loader.py`: Validate and load all configs into `universal_data`.

---

## Phase 1: Authentication System
**Objective:** robust, automated login flow to obtain Upstox Access Tokens.

- [x] **Auth Manager Module (`modules/auth_manager.py`)**
    - [x] Implement Playwright automation for login (Mobile -> OTP -> PIN).
    - [x] Implement Auth Code Capture & Exchange for Access Token.
    - [x] Implement Token Caching (`data/token.json`).
    - [x] Implement Token Expiry Validation (Re-login if token is expired).
    - [x] **New:** Add `force_fetch_auth` flag support from Config.

---

## Phase 2: Instrument Master & Data Governance
**Objective:** efficiently manage static instrument definitions (Indices, Options) and support UI selection.

- [ ] **Instrument Master Module (`modules/instrument_master.py`)**
    - [ ] **Download Logic:** Fetch `complete.json.gz` from Upstox.
    - [ ] **Caching Strategy:** Implement "6 AM Refresh" logic (only download if file is older than today 06:00 AM IST or `force_fetch_instrument` is True).
    - [ ] **Parsing Logic:** 
        - [ ] Filter dynamically based on `settings.screener.underlying` (NIFTY/BANKNIFTY).
        - [ ] Fix naming ambiguities (e.g., mapping "NIFTY" -> "Nifty 50").
        - [ ] Extract Index Keys and Option Keys.
    - [ ] **Master Export:** Generate `data/options_index_master.json` containing the full nested structure of the selected underlying.
    - [ ] **UI Helper Export:** Generate `data/available_indices.csv` (Simple list of available Indices for UI Dropdowns to load instantly).
    - [ ] **Universal Data Population:** Load the processed master into `universal_data["instruments"]`.

---

## Phase 3: Real-Time Data Pipeline
**Objective:** High-performance WebSocket handling and data normalization.

- [ ] **WebSocket Client (`modules/market_data_ws.py`)**
    - [ ] Implement Upstox V3 SDK `MarketDataStreamer`.
    - [ ] **Subscription Logic:** Subscribe to the `instrument_key` of the underlying Index + all Options in the master.
    - [ ] **Event Handlers:**
        - [ ] `on_open`: Update Connection Status.
        - [ ] `on_message`: Parse V3 Dict response (LTP, OI, Greeks).
        - [ ] `on_error`: Error logging and auto-reconnect.
    - [ ] **Orchestrator Support:** Methods to `subscribe()` and `unsubscribe()` dynamically (for hot-swapping indices).

- [ ] **Data Store (`modules/store.py`)**
    - [ ] **Structure:** Create a flat, high-speed dictionary `universal_data["store"]` for live ticks.
    - [ ] **Separation of Concerns:** Keep Static Data (Phase 2) separate from Live Data (Phase 3) in memory to prevent race conditions.
    - [ ] **Update Logic:** 
        - [ ] Update `ltp`, `volume`, `oi`, `vtt`.
        - [ ] Calculate `oi_change` (Current OI - Previous OI).

---

## Phase 4: Output Pipeline (Google Sheets)
**Objective:** Batch-write live market data to the cloud for analysis.

- [ ] **Sheets Writer (`modules/sheets_writer.py`)**
    - [ ] **Authentication:** Authenticate using Service Account (`credentials.json`).
    - [ ] **Initialization:** Open Spreadsheet -> Select Worksheet -> Clear/Setup Headers.
    - [ ] **Batching Engine:** 
        - [ ] Accumulate updates in a buffer.
        - [ ] Flush to Sheets every `N` seconds or `N` rows (Configurable).
    - [ ] **Formatting:** Apply Header styles and Freeze rows programmatically.
    - [ ] **Dynamic Resize:** Handle changing number of rows (e.g., if Option Chain size changes).

- [ ] **CSV Backup (Optional)**
    - [ ] Write live snapshot to `data/exports.csv` periodically.

---

## Phase 5: User Interface (GUI)
**Objective:** A control center to monitor the system and switch instruments.

- [ ] **Main Window (`UI/app.py`)**
    - [ ] Sidebar for navigation.
    - [ ] Status Bar (Auth Status, WS Status, Last Tick Time).

- [ ] **Views (`UI/views.py`)**
    - [ ] **Dashboard:**
        - [ ] Dropdown: Select Index (Populated from `available_indices.csv`).
        - [ ] Buttons: Start/Stop Feed, Force Refresh.
        - [ ] Live Table: Merged view of `Instruments` (Strike/Expiry) + `Store` (LTP/OI).
    - [ ] **Logs Console:** Live scrolling view of system logs.
    - [ ] **Settings View:** Quick toggle for Config flags.

- [ ] **Orchestrator Logic (`modules/orchestrator.py`)**
    - [ ] Implement "Hot Swap":
        1. Unsubscribe old keys.
        2. Clear Store.
        3. Load new Instrument Master.
        4. Subscribe new keys.
        5. Refresh UI Table.

---

## Phase 6: Cloud Processing (Google Apps Script)
**Objective:** Server-side processing of the raw data pushed by Python.

- [ ] **Apps Script Deployment**
    - [ ] Create `fillLogs()` function.
    - [ ] Implement Time-Window logic (09:15 - 15:30).
    - [ ] Implement logic to read from the Python-updated Sheet and append to a History Log Sheet.
    - [ ] Setup Time-driven triggers (Every 1 minute).

---

## Phase 7: Final Integration & Optimization
**Objective:** Ensure all modules work linearly and robustly.

- [ ] **Main Entry Point (`main.py`)**
    - [ ] Finalize the linear startup sequence.
    - [ ] Ensure clean shutdown (Thread cleanup).
- [ ] **Testing**
    - [ ] Verify Token Refresh after expiry.
    - [ ] Verify 6 AM Instrument Refresh.
    - [ ] Verify WebSocket reconnection on internet loss.