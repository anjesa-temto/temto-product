# TEMTO Mode Patch

## Canonical config key

The bot now uses a single canonical key:

- `mode`: `"backtest" | "paper" | "live"`

Legacy flags are derived automatically for backwards compatibility:

- `paper_mode`
- `allow_live_trading`

### Behavior

- `mode="backtest"` -> paper_mode=True, allow_live_trading=False
- `mode="paper"`    -> paper_mode=True, allow_live_trading=False
- `mode="live"`     -> paper_mode=False, allow_live_trading=True

Backtest launcher (`scripts/run_backtest.py`) forces `mode="backtest"` at runtime for safety.

GUI paper toggle keeps `mode` in sync (`paper` <-> `live`).
