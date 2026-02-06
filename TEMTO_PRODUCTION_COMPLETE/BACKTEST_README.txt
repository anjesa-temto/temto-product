BACKTEST (Binance Spot) – TEMTO

Voraussetzungen:
  - Aktivierte venv
  - pip install -r requirements.txt

Start (30 Tage, alle in config aktivierten Coins):
  python .\scripts\run_backtest.py --days 30

Nur bestimmte Coins:
  python .\scripts\run_backtest.py --days 30 --coins BTCUSDT,SOLUSDT,XRPUSDT

Shorts deaktivieren:
  python .\scripts\run_backtest.py --days 30 --no-shorts

Output:
  backtest_results\backtest_YYYYMMDD_HHMMSS\
    - summary.csv
    - trades_<COIN>.csv

Strategie:
  - Base TF: 1h (60m)
  - Secondary TF: 4h (240m)
  - Long-Entry (LIVE-parity):
      (MACD-CrossUp(1h) AND RSI(1h)  < bLong60 )
       OR
      (MACD-CrossUp(4h) AND RSI(4h) < bLong240)
  - Exit (LIVE-parity):
      SL/TP intrabar auf 1h (Low/High)
      oder MACD-CrossDown(1h) / MACD-CrossDown(4h) zum Close
  - Spot LONG-only (Shorts aktuell nicht aktiv)
  - Eine Position pro Coin gleichzeitig

Hinweis:
  Candle-Backtests können bei SL+TP im gleichen Candle nicht die Reihenfolge wissen.
  Wir verwenden konservativ: SL hat Priorität (Worst-Case).
