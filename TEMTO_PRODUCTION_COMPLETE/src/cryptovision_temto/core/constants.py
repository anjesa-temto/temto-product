# -*- coding: utf-8 -*-
"""
Central constants and defaults for CryptoVision TEMTO Ultimate.
Keep this file free of heavy imports (pandas/numpy/matplotlib).
"""

from cryptovision_temto.version import VERSION

CONFIG_FILE = "cryptovision_temto_config.json"

# Theme Colors
UI_BG = "#0d1117"
PANEL_BG = "#161b22"
TEXT = "#c9d1d9"
MUTED = "#8b949e"
GREEN = "#00c853"
RED = "#ff4444"
YELLOW = "#ffd700"
BLUE = "#58a6ff"
PURPLE = "#b26cff"
GRID_ALPHA = 0.12

DEFAULT_CONFIG = {
    "refresh_interval": 60,
    "rest_fallback_interval": 5,
    "ui_price_interval_ms": 200,
    "rest_price_poll_s": 5,
    "max_workers": 16,
    "sound_enabled": True,
    "sound_cooldown_minutes": 10,

    # Phase 1: risk/signal governance
    "kill_switch": False,
    "signal_cooldown_minutes": 60,
    # Event journal (CSV)
    "journal_file": "events_journal.csv",

    # Window behavior
    "window_maximize_on_open": False,
    "start_from_utc": "2024-12-04 00:00:00",

    # Unified run mode: "backtest" | "paper" | "live"
    # Canonical. Legacy keys paper_mode/allow_live_trading are derived from this.
    "mode": "paper",

    # Paper trading (safe default: ON)
    "paper_mode": True,
    "paper_start_balance_usdt": 1000.0,
    "paper_trade_usdt": 50.0,
    "paper_fee_rate": 0.0004,
    # Hard safety: real trading blocked unless explicitly enabled
    "allow_live_trading": False,

    "use_adaptive_rsi": False,
    "adaptive_strength": 10.0,

    "rsi_len": 14,
    "macd_fast": 12,
    "macd_slow": 26,
    "macd_signal": 9,
    "atr_len": 14,
    "atr_sma_len": 200,

    "use_atr_sl": False,
    "atr_sl_factor": 1.2,
    "use_atr_tp": False,
    "atr_tp_factor": 2.0,

    "kline_limit_1h": 500,
    "kline_limit_4h": 500,

    "chart_show_signal_text": True,
    "chart_max_signal_labels": 35,

    "chart_show_ema": True,
    "table_show_rsi_colors": True,

    "chart_show_rsi": True,
    "chart_show_macd": True,

    "pionex_futures": {
        "enabled": False,
        "cooldown_seconds": 12,
        "send_on": {
            "LONG": True,
            "SHORT": True,
            "EXIT_LONG": True,
            "EXIT_SHORT": True,
        },
    },

    "pionex_futures_bots": {},
    "coin_overrides": {},
    "use_coin_overrides": True,

    "coins": {
        "BTCUSDT": {"name": "Bitcoin", "enabled": True},
        "ETHUSDT": {"name": "Ethereum", "enabled": True},
        "SOLUSDT": {"name": "Solana", "enabled": True},
        "XRPUSDT": {"name": "XRP", "enabled": True},
        "ADAUSDT": {"name": "Cardano", "enabled": True},
        "AVAXUSDT": {"name": "Avalanche", "enabled": True},
        "XLMUSDT": {"name": "Stellar", "enabled": True},

        "SUIUSDT": {"name": "Sui", "enabled": False},
        "ARBUSDT": {"name": "Arbitrum", "enabled": False},
        "HBARUSDT": {"name": "Hedera", "enabled": False},
        "BNBUSDT": {"name": "BNB", "enabled": False},
        "DOGEUSDT": {"name": "Dogecoin", "enabled": False},
        "DOTUSDT": {"name": "Polkadot", "enabled": False},
        "LINKUSDT": {"name": "Chainlink", "enabled": False},
        "LTCUSDT": {"name": "Litecoin", "enabled": False},
        "TRXUSDT": {"name": "TRON", "enabled": False},
        "BCHUSDT": {"name": "BitcoinCash", "enabled": False},
        "UNIUSDT": {"name": "Uniswap", "enabled": False},
        "OPUSDT": {"name": "Optimism", "enabled": False},
        "APTUSDT": {"name": "Aptos", "enabled": False},
        "NEARUSDT": {"name": "NEAR", "enabled": False},
        "INJUSDT": {"name": "Injective", "enabled": False},
        "MATICUSDT": {"name": "Polygon", "enabled": False},
        "TONUSDT": {"name": "Toncoin", "enabled": False},
        "SHIBUSDT": {"name": "Shiba Inu", "enabled": False},
    },
}

PRICE_DECIMALS = {
    "BTCUSDT": 2,
    "ETHUSDT": 2,
    "NEARUSDT": 5,
    "SUIUSDT": 5,
    "SOLUSDT": 3,
    "AVAXUSDT": 3,
    "XRPUSDT": 5,
    "ADAUSDT": 5,
    "XLMUSDT": 5,
    "SHIBUSDT": 8,
}

DEFAULT_PARAMS = dict(
    baseLong60=40.0,
    baseLong240=37.0,
    baseShort60=72.0,
    baseShort240=67.0,
    sl=3.35,
    tp=8.25,
)

COIN_PARAMS = {
    "BTCUSDT": dict(baseLong60=38.0, baseLong240=35.0, baseShort60=72.0, baseShort240=69.0, sl=2.4, tp=6.5),
    "ETHUSDT": dict(baseLong60=43.0, baseLong240=40.0, baseShort60=72.0, baseShort240=69.0, sl=2.4, tp=6.5),
    "SOLUSDT": dict(baseLong60=54.0, baseLong240=51.0, baseShort60=68.0, baseShort240=65.0, sl=4.0, tp=9.0),
    "XRPUSDT": dict(baseLong60=50.0, baseLong240=45.0, baseShort60=70.0, baseShort240=65.0, sl=2.7, tp=7.5),
    "ADAUSDT": dict(baseLong60=48.0, baseLong240=45.0, baseShort60=68.0, baseShort240=65.0, sl=2.7, tp=8.25),
    "AVAXUSDT": dict(baseLong60=60.0, baseLong240=57.0, baseShort60=63.0, baseShort240=60.0, sl=4.0, tp=8.5),
    "XLMUSDT": dict(baseLong60=50.0, baseLong240=47.0, baseShort60=67.0, baseShort240=64.0, sl=2.7, tp=7.5),
}
