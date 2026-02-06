v4.7 additions
-------------
- Statusbar shows full config path + active overrides file path
- Added 'Test Override' button (writes a small override for the currently selected coin into user_data)
- Keeps Presets disabled (Manual only) and Console remains source-of-truth when Overrides are OFF

CryptoVision TEMTO – Patch: Per-Coin RSI + TP/SL Settings (CSV-driven)
================================================================

What this patch provides
------------------------
- config/coin_settings.csv
  Your per-coin RSI thresholds (60min & 240min) and best SL/TP ranges.

- cryptovision/config/coin_settings.py
  Loader + data model. Supports SL/TP ranges like "2.5–3.3" and resolves to concrete numbers via policy:
    - policy="min"  -> (sl_min, tp_min)
    - policy="mid"  -> midpoint (default; recommended)
    - policy="max"  -> (sl_max, tp_max)

How to wire into your code (exact places)
-----------------------------------------
Because I do not have your project source code (only backtest_results were uploaded),
I cannot safely edit/replace your existing files. This patch is drop-in; you connect it in 2 places:

1) In scripts/run_backtest.py (or wherever you create the strategy/backtester):
   - Load the settings once.
   - Pass the store into your strategy OR keep it globally accessible.

   Example:

       from cryptovision.config.coin_settings import CoinSettingsStore

       store = CoinSettingsStore(r"C:\cryptovision_temto_v2\config\coin_settings.csv")
       store.load()

       # later, for each symbol:
       settings = store.get(symbol)
       if settings is None:
           # fallback to your defaults
           ...
       rsi_long = settings.rsi.long_60  # or long_240, depending on timeframe
       params = settings.resolve_tp_sl(policy="mid")
       sl_pct = params.sl_pct
       tp_pct = params.tp_pct

2) In the strategy logic where you:
   - compute RSI thresholds (long/short)
   - compute SL/TP levels at entry

   Use per-symbol thresholds and per-symbol tp/sl.

Mapping timeframe -> which RSI threshold column
-----------------------------------------------
- If you trade on 60-minute candles: use long_60 / short_60
- If you trade on 240-minute candles: use long_240 / short_240

Notes / Safety gates
--------------------
- If a symbol is not in the CSV, keep your existing defaults.
- Consider enforcing min-trades / walk-forward gates to avoid overfitting.

If you upload your source code as a ZIP (the full C:\cryptovision_temto_v2 project or at least scripts/ + cryptovision/),
I will apply this patch directly into your files and return a complete updated project ZIP.


## Silent start (no black CMD window)
- Double click `START_TEMTO_SILENT.vbs` (recommended).
- `start_cryptovision.bat` is for debugging and will show a console.
