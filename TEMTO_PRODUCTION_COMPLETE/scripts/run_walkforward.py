# -*- coding: utf-8 -*-
from __future__ import annotations

import os
from cryptovision_temto.core.strategy_matrix import build_coin_overrides
import json
import time
from pathlib import Path

from cryptovision_temto.walkforward.runner import run_walkforward, WFConfig, Gates

def main() -> None:
    root = Path(__file__).resolve().parents[1]
    cfg_path = root / "cryptovision_temto_config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

    symbols = cfg.get("coins", [])
    overrides = cfg.get("coin_overrides", {}) or {}

    # Normalize overrides to what backtest.runner expects:
    # backtest uses keys: baseLong60/baseLong240/baseShort.. sl/tp; compute.py maps GUI keys.
    # Here we pass overrides as-is; ensure your overrides include sl_pct/tp_pct or sl/tp and bLong60/bLong240.
    cfg_coin_params = {sym: (overrides.get(sym, {}) or {}) for sym in symbols}

    # Walk-forward time range: last 210 days by default
    end_ms = int(time.time()*1000)
    start_ms = end_ms - 210*24*60*60*1000

    db_path = root / "walkforward_results.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db_path = str(db_path)
    schema_sql_path = root / "schema_walkforward.sql"
    if not schema_sql_path.exists():
        raise SystemExit(f"Schema SQL not found: {schema_sql_path}")
    schema_sql_path = str(schema_sql_path)

    run_id = run_walkforward(
        db_path=db_path,
        schema_sql_path=schema_sql_path,
        strategy_id="temto_rsi_threshold_sltp_v1",
        schema_version="1.0",
        symbols=symbols,
        cfg_coin_params=cfg_coin_params,
        start_ms=start_ms,
        end_ms=end_ms,
        wf_cfg=WFConfig(select_days=90, oos_days=30, step_days=30),
        gates=Gates(min_trades=20, min_profit_factor=1.15, min_ev_per_trade=0.0, max_drawdown_pct=12.0),
        rsi_len=int(cfg.get("rsi_len", 11))
    )

    print(f"Walk-forward done. run_id={run_id}")
    print(f"DB: {db_path}")

if __name__ == "__main__":
    main()
