# Market Data Screener — Modular Design (Updated)

---

## 1) Root Repository Tree

```
Market Data Screener/
│
├── main.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── configs/
│   ├── settings.json
│   ├── credentials.example.json
│   └── credentials.json                # gitignored
│
├── data/                                # gitignored (except .gitkeep)
│   └── .gitkeep
│
├── docs/
│   ├── modular_design.md
│   └── project_plan.md
│
├── utils/
│   ├── utilities.py
│   ├── logger.py
│   ├── config_loader.py
│   ├── app_boot.py
│   └── universal_data.py
│
├── modules/
│   ├── auth_manager.py
│   ├── instrument_master.py
│   ├── market_data_ws.py
│   ├── sheets_writer.py
│   ├── store.py
│   └── orchestrator.py
│
└── UI/
    ├── app.py
    ├── views.py
    └── widgets.py
```

---

## 2) Universal Data Contract

### 2.1 Universal dict (passed everywhere)

```python
universal_data = {
  "cfg": {},
  "creds": {},

  "status": {},
  "logs": {},

  "auth": {},
  "instruments": {},
  "ws": {},
  "store": {},
  "output": {}
}
```

### 2.2 `status` (single unified status key)

```python
"status": {
  "system": {
    "state": "IDLE|RUNNING|ERROR",
    "uptime_sec": 0,
    "started_at_ist": ""
  },
  "auth": {
    "state": "OK|EXPIRED|FETCHING|FAILED",
    "valid_until_ist": "",
    "last_login_ist": ""
  },
  "instruments": {
    "state": "LOADED|REFRESHING|ERROR",
    "last_updated_ist": ""
  },
  "ws": {
    "state": "IDLE|CONNECTING|CONNECTED|DISCONNECTED",
    "ticks_sec": 0,
    "last_tick_ist": "",
    "subscribed_count": 0
  },
  "sheets": {
    "state": "IDLE|WRITING|ERROR",
    "queued_rows": 0,
    "last_flush_ist": ""
  }
}
```

### 2.3 `logs` (tagged logs + multi-tag)

```python
"logs": {
  "system": [],
  "auth": [],
  "ws": [],
  "sheets": [],
  "instruments": [],
  "errors": []
}
```

Logging rules:

* tag values: `system`, `auth`, `ws`, `sheets`, `instruments`, `errors`
* multi-tag support: `ws+sheets`, `system+auth` (duplicate write allowed)

---

## 3) `utils/` Folder Responsibilities

### `utils/utilities.py`

* safe JSON read/write
* time helpers (IST formatting)
* safe file/folder ops
* small reusable helpers

### `utils/logger.py`

* central logger init
* file logging: `data/logs.txt`
* tagged log writer into `universal_data["logs"]`

### `utils/config_loader.py`

* load `configs/settings.json`
* load `configs/credentials.json`
* validate required keys
* populate:

  * `universal_data["cfg"]`
  * `universal_data["creds"]`

### `utils/app_boot.py`

* ensure folders exist
* init logger
* boot diagnostics
* populate:

  * `status.system.started_at_ist`

### `utils/universal_data.py`

* `initialize_universal_data()`
* prepares the full standard dict contract

---

## 4) `modules/` Folder Responsibilities

### `modules/auth_manager.py`

* Playwright login (original tuned flow)
* TOTP
* exchange auth code → access token
* cache token: `data/token.json`
* update:

  * `universal_data["auth"]`
  * `universal_data["status"]["auth"]`
  * `universal_data["logs"]["auth"]`

### `modules/instrument_master.py`

* download instrument master JSON `.gz`
* parse
* build underlying registry + option-chain master
* write generated index master into `data/`
* update:

  * `universal_data["instruments"]`
  * status/logs

### `modules/market_data_ws.py`

* connect/disconnect
* subscribe/unsubscribe keys
* decode protobuf stream
* normalized tick events
* update:

  * `universal_data["ws"]`
  * `universal_data["store"]`
  * `universal_data["status"]["ws"]`
  * `universal_data["logs"]["ws"]`

### `modules/store.py`

* latest tick cache
* stats (ticks/sec, last tick time)
* snapshot API for UI

### `modules/sheets_writer.py`

* continuous batched append
* formatting (header, freeze, auto resize)
* update:

  * `universal_data["output"]`
  * `universal_data["status"]["sheets"]`
  * `universal_data["logs"]["sheets"]`

### `modules/orchestrator.py`

* linear backend coordinator
* hooks:

  * `start(universal_data)`
  * `stop(universal_data)`
  * `reconnect(universal_data)`

---

## 5) Main File Rule

### `main.py` contains only

* imports
* initialize universal_data
* linear calls

Example linear startup:

```python
ud = initialize_universal_data()
boot(ud)
load_registry(ud)
auth(ud)
process_instruments(ud)
start_ws(ud)
launch_ui(ud)
```
