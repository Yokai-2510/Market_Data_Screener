from __future__ import annotations

import threading
import time
import upstox_client
from loguru import logger
from utils.utilities import now_ist_str

# -----------------------------
# Greedy Parser Logic
# -----------------------------
def _update_node(feed: dict, node: dict) -> None:
    """
    Updates a node in-place. Uses 'Greedy' logic to find data in multiple 
    possible locations (Root vs Nested) based on Upstox V3 behavior.
    """
    # 1. Identify the Feed Block
    ff = feed.get("fullFeed") or feed.get("ff") or {}
    # Upstox uses indexFF for Indices and marketFF for Options/Stocks
    full_feed = ff.get("marketFF") or ff.get("indexFF")
    
    if not full_feed: 
        return

    # 2. LTP & Close Price (Inside 'ltpc')
    if ltpc := full_feed.get("ltpc"):
        ltp = float(ltpc.get("ltp", 0))
        cp = float(ltpc.get("cp", 0))
        # Use LTP if available, otherwise fallback to Close Price
        node["ltp"] = ltp if ltp > 0 else cp
        node["ltt"] = ltpc.get("ltt")

    # 3. Daily Volume (Inside 'marketOHLC' -> 'ohlc' index 0)
    if ohlc_container := full_feed.get("marketOHLC", {}).get("ohlc"):
        if len(ohlc_container) > 0:
            # We take the 1d interval for cumulative daily volume
            d = ohlc_container[0]
            node["volume"] = int(d.get("vol", 0))

    # 4. GREEDY EXTRACTION: OI, VTT, IV
    # These often sit at the root of 'marketFF' in the V3 SDK
    ef = full_feed.get("eFeedDetails") or {}
    gr = full_feed.get("optionGreeks") or {}
    
    # IV Lookup: Check root first (standard V3), then nested blocks
    iv = full_feed.get("iv") or ef.get("iv") or gr.get("iv") or 0
    node["iv"] = float(iv)

    # OI Lookup: Check root first, then eFeed
    current_oi = float(full_feed.get("oi") or ef.get("oi") or 0)
    if current_oi > 0:
        prev_oi = node.get("oi", 0)
        node["oi"] = current_oi
        # Value Traded Total
        node["vtt"] = float(full_feed.get("vtt") or ef.get("vtt") or 0)
        
        # OI Change Logic (Change relative to the first tick captured this session)
        if prev_oi != 0:
             node["oi_change"] = current_oi - prev_oi

    # 5. Greeks (Delta, Theta, Gamma, Vega)
    # Check both the Greeks block and the root (Upstox sometimes flattens these)
    node.update({
        "delta": float(gr.get("delta") or full_feed.get("delta") or 0),
        "theta": float(gr.get("theta") or full_feed.get("theta") or 0),
        "gamma": float(gr.get("gamma") or full_feed.get("gamma") or 0),
        "vega": float(gr.get("vega") or full_feed.get("vega") or 0)
    })


# -----------------------------
# WebSocket Service Class
# -----------------------------
class WebSocketManager:
    def __init__(self, universal_data: dict):
        self.ud = universal_data
        self.cfg = universal_data["cfg"]
        self.status = universal_data["status"]["ws"]
        self.lock = universal_data["sys"]["lock"]
        
        self.streamer = None
        self.current_underlying = None
        self.key_map = {}  # O(1) Lookup: { instrument_key: dict_reference }
        self.running = False

    def _build_key_map(self, underlying: str) -> list[str]:
        """Maps instrument keys to their specific dictionary nodes in universal_data."""
        self.key_map.clear()
        try:
            data = self.ud["instruments"]["option_indexes"][underlying]
            
            # Map the Index (Spot)
            if idx_key := data["index_details"].get("instrument_key"):
                self.key_map[idx_key] = data["index_details"]

            # Map all Options in the chain
            for details in data["option_chain"].values():
                if k := details.get("instrument_key"):
                    self.key_map[k] = details
            
            return list(self.key_map.keys())
        except KeyError:
            logger.error(f"WS: Instruments for {underlying} not found in universal_data.")
            return []

    def _on_message(self, message: dict):
        """Process incoming ticks and update universal_data in-place."""
        feeds = message.get("feeds", {})
        if not feeds: 
            return
        
        with self.lock:
            # Update Status Metrics
            self.status["ticks_sec"] += len(feeds)
            self.status["last_tick_ist"] = now_ist_str()
            
            # Update each instrument node
            for key, feed_data in feeds.items():
                if node := self.key_map.get(key):
                    _update_node(feed_data, node)

    def _start_streamer(self, keys: list[str]):
        """Connects the Upstox MarketDataStreamerV3."""
        token = self.ud["auth"]["access_token"]
        if not token: 
            return

        perf = self.cfg.get("performance", {})
        reconnect_interval = int(perf.get("ws_reconnect_interval_sec", 3))

        # Initialize API Configuration
        config = upstox_client.Configuration()
        config.access_token = token

        self.streamer = upstox_client.MarketDataStreamerV3(
            upstox_client.ApiClient(config),
            instrumentKeys=keys,
            mode="full"
        )

        # Event Handlers
        self.streamer.on("open", lambda: self._update_status("CONNECTED", f"Streaming {len(keys)} keys"))
        self.streamer.on("message", self._on_message)
        self.streamer.on("error", lambda e: self._update_status("ERROR", str(e)))
        self.streamer.on("close", lambda: self._update_status("DISCONNECTED", "Connection closed"))

        # Configure Auto Reconnect
        self.streamer.auto_reconnect(True, reconnect_interval, 50)
        
        # Start connection (Blocking call)
        self.streamer.connect()

    def _update_status(self, state: str, log_msg: str):
        self.status["state"] = state
        if state == "ERROR":
            logger.error(f"WS: {log_msg}")
        else:
            logger.info(f"WS: {log_msg}")

    def _monitor_loop(self):
        """Reactive loop: Monitors config for underlying changes and hot-swaps subscriptions."""
        perf = self.cfg.get("performance", {})
        loop_interval = perf.get("monitor_loop_interval_sec", 1.0)
        
        logger.info("🕵️ WS Monitor: Service Started")
        
        while self.running:
            target = self.cfg["screener"]["underlying"]
            
            # Detect Change in Active Instrument
            if target != self.current_underlying:
                logger.info(f"🔄 WS Monitor: Detected switch {self.current_underlying} -> {target}")
                
                # 1. Kill existing connection
                if self.streamer:
                    try:
                        self.streamer.disconnect()
                    except Exception:
                        pass
                
                # 2. Map New Keys
                keys = self._build_key_map(target)
                if not keys:
                    time.sleep(2)
                    continue
                
                # 3. Connect New Session
                self.current_underlying = target
                threading.Thread(target=self._start_streamer, args=(keys,), daemon=True).start()
                
            time.sleep(loop_interval)

    def start(self):
        """Launches the monitor thread."""
        self.running = True
        t = threading.Thread(target=self._monitor_loop, daemon=True, name="WS_Monitor")
        t.start()


# -----------------------------
# Public Entry Point
# -----------------------------
def start_websocket_service(universal_data: dict) -> None:
    """Initializes and starts the reactive WebSocket manager."""
    manager = WebSocketManager(universal_data)
    manager.start()