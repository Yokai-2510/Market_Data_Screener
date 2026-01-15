# Market Data Screener — Project Plan

---

## Phase 0 — Repository Setup

* Create repository root folder: `Market-Data-Screener/`
* Create folders:

  * `modules/`
  * `UI/`
  * `config/`
  * `configs/`
  * `data/`
* Add file: `requirements.txt`
* Add file: `.gitignore`
* Add file: `README.md`
* Add file: `main.py`
* Add file: `config/config.yaml`
* Add file: `configs/credentials.example.json`
* Add file (local only): `configs/credentials.json`
* Add placeholder file: `data/.gitkeep`

**Phase 0 Test**

* Run: `python main.py`

---

## Phase 1 — Boot + Config Loading

* Add module: `modules/utils.py`

  * logging
  * JSON read/write helpers
  * IST datetime helpers
* Add module: `modules/config_loader.py`

  * load `config/config.yaml`
  * load `configs/credentials.json`
  * validate required keys

**Phase 1 Test**

* Run: `python main.py --config-test`

---

## Phase 2 — Authentication (Access Token)

* Add module: `modules/auth_manager.py`

  * Playwright login automation
  * TOTP generation
  * OAuth code capture
  * access token fetch
  * token cache: `data/token.json`
  * token reuse based on reset time

**Phase 2 Test**

* Run: `python main.py --auth-test`

---

## Phase 3 — Instrument Master

* Add module: `modules/instrument_master.py`

  * download instrument master `.json.gz`
  * decompress + parse
  * cache locally
  * symbol/key lookup
  * build subscription keys from config

**Phase 3 Test**

* Run: `python main.py --instruments-test`

---

## Phase 4 — Market Data WebSocket

* Add module: `modules/market_data_ws.py`

  * connect/disconnect
  * subscribe/unsubscribe
  * protobuf decode
  * normalized tick event output
  * reconnect logic

**Phase 4 Test**

* Run: `python main.py --ws-test`

---

## Phase 5 — Backend Pipeline

* Add module: `modules/store.py`

  * latest tick cache
  * stats (ticks/sec, last tick time)
  * snapshot API
* Add module: `modules/writer.py`

  * CSV batching writer
  * export path: `data/exports.csv`
* Add module: `modules/orchestrator.py`

  * Auth → Instruments → WS → Store/Writer
  * start/stop/reconnect hooks

**Phase 5 Test**

* Run: `python main.py --pipeline-test`

---

## Phase 6 — UI

* Add file: `UI/app.py`

  * CTk window + layout
  * sidebar router
* Add file: `UI/views.py`

  * dashboard view
  * live monitor view
  * instruments view
  * config view
  * export/logs view
  * status view
* Add file: `UI/widgets.py`

  * stat cards
  * sidebar buttons
  * live table widget

**Phase 6 Test**

* Run: `python main.py`
