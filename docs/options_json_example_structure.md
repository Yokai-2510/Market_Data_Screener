{
  "meta": {
    "source": "upstox_instruments_complete_json_gz",
    "generated_at_ist": "YYYY-MM-DD HH:MM:SS",
    "instrument_master_url": "https://assets.upstox.com/market-quote/instruments/exchange/complete.json.gz"
  },

  "option_indexes": {
    "NIFTY": {
      "index_details": {
        "underlying_symbol": "NIFTY",
        "underlying_key": "NSE_INDEX|Nifty 50",
        "underlying_type": "INDEX",
        "instrument_key": "NSE_INDEX|Nifty 50",
        "trading_symbol": "NIFTY",
        "segment": "NSE_FO",
        "exchange": "NSE",
        "lot_size": 50,
        "tick_size": 0.05
      },

      "option_chain": {
        "NIFTY 23000 CE 15 JAN 26": {
          "trading_symbol": "NIFTY 23000 CE 15 JAN 26",
          "instrument_key": "NSE_FO|123456",
          "instrument_type": "CE",
          "strike_price": 23000.0,
          "weekly": true,
          "expiry": 1768435200000,
          "expiry_formatted_ist": "2026-01-15 15:30:00"
        },

        "NIFTY 23000 PE 15 JAN 26": {
          "trading_symbol": "NIFTY 23000 PE 15 JAN 26",
          "instrument_key": "NSE_FO|123457",
          "instrument_type": "PE",
          "strike_price": 23000.0,
          "weekly": true,
          "expiry": 1768435200000,
          "expiry_formatted_ist": "2026-01-15 15:30:00"
        }
      }
    },

    "BANKNIFTY": {
      "index_details": {
        "underlying_symbol": "BANKNIFTY",
        "underlying_key": "NSE_INDEX|Nifty Bank",
        "underlying_type": "INDEX",
        "instrument_key": "NSE_INDEX|Nifty Bank",
        "trading_symbol": "BANKNIFTY",
        "segment": "NSE_FO",
        "exchange": "NSE",
        "lot_size": 15,
        "tick_size": 0.05
      },

      "option_chain": {
        "BANKNIFTY 48000 CE 16 JAN 26": {
          "trading_symbol": "BANKNIFTY 48000 CE 16 JAN 26",
          "instrument_key": "NSE_FO|333111",
          "instrument_type": "CE",
          "strike_price": 48000.0,
          "weekly": true,
          "expiry": 1768521600000,
          "expiry_formatted_ist": "2026-01-16 15:30:00"
        }
      }
    }
  }
}
