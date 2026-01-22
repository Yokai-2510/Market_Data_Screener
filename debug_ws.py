import json
import threading
import time
import sys
import upstox_client
from pathlib import Path

# File Paths
TOKEN_FILE = "data/token.json"
MASTER_FILE = "data/options_index_master.json"
OUTPUT_FILE = "debug_ws_output.json"

def main():
    print("--- 🔍 DEBUGGING WEBSOCKET FEED (SIMPLE) ---")

    # 1. Load Access Token
    try:
        with open(TOKEN_FILE, "r") as f:
            token_data = json.load(f)
            access_token = token_data.get("access_token")
            if not access_token:
                raise ValueError("Token file empty")
        print(f"✅ Token Loaded")
    except Exception as e:
        print(f"❌ Error loading token: {e}")
        return

    # 2. Find Instrument Keys (Index + 60000 CE/PE)
    keys_to_subscribe = []
    
    try:
        print("📂 Reading Instrument Master...")
        with open(MASTER_FILE, "r") as f:
            data = json.load(f)
            
        bn_data = data["option_indexes"]["BANKNIFTY"]
        
        # A. Index Key
        idx_key = bn_data["index_details"]["instrument_key"]
        keys_to_subscribe.append(idx_key)
        print(f"🎯 Index Key: {idx_key}")

        # B. Find 60000 CE & PE (Nearest Expiry)
        chain = bn_data["option_chain"]
        
        # Filter for Strike 60000
        strike_60k = [
            details for details in chain.values() 
            if details["strike_price"] == 60000.0
        ]
        
        # Sort by Expiry
        strike_60k.sort(key=lambda x: x["expiry"])
        
        # Get CE and PE
        ce_found = None
        pe_found = None
        
        for item in strike_60k:
            if not ce_found and item["option_type"] == "CE":
                ce_found = item
            if not pe_found and item["option_type"] == "PE":
                pe_found = item
            if ce_found and pe_found:
                break
        
        if ce_found:
            keys_to_subscribe.append(ce_found["instrument_key"])
            print(f"🎯 CE Key: {ce_found['instrument_key']} ({ce_found['trading_symbol']})")
        
        if pe_found:
            keys_to_subscribe.append(pe_found["instrument_key"])
            print(f"🎯 PE Key: {pe_found['instrument_key']} ({pe_found['trading_symbol']})")

    except Exception as e:
        print(f"❌ Error finding keys: {e}")
        return

    # 3. Start WebSocket
    configuration = upstox_client.Configuration()
    configuration.access_token = access_token

    streamer = upstox_client.MarketDataStreamerV3(
        upstox_client.ApiClient(configuration),
        instrumentKeys=keys_to_subscribe,
        mode="full"
    )

    def on_open():
        print("\n🟢 WebSocket Connected. Listening for data...\n")

    def on_message(message):
        # Print to console
        # print(json.dumps(message, indent=2))
        
        # Write/Append to file
        with open(OUTPUT_FILE, "a") as f:
            f.write(json.dumps(message, indent=2) + ",\n")
        
        print(f"✅ Packet received and saved to {OUTPUT_FILE}")

    def on_error(e):
        print(f"🔴 Error: {e}")

    streamer.on("open", on_open)
    streamer.on("message", on_message)
    streamer.on("error", on_error)
    
    streamer.connect()

if __name__ == "__main__":
    main()