# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse

# Ensure src on sys.path (MUST be before any cryptovision_temto imports)
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from cryptovision_temto.core.logging_setup import setup_logging
from cryptovision_temto.core.config import load_config
from cryptovision_temto.core.strategy_matrix import build_coin_overrides
from cryptovision_temto.backtest.runner import run_backtest


def main() -> None:
    parser = argparse.ArgumentParser(
        description="TEMTO Backtest (Binance Spot) - config-driven, per-coin filters/ATR/exit."
    )
    parser.add_argument("--days", type=int, default=30, help="Number of days to backtest (default: 30)")
    parser.add_argument(
        "--coins",
        type=str,
        default="",
        help="Comma-separated symbols (e.g. BTCUSDT,SOLUSDT). Empty = use enabled coins in config.",
    )
    parser.add_argument("--out", type=str, default="backtest_results", help="Output directory (default: backtest_results)")
    parser.add_argument("--no-shorts", action="store_true", help="Disable short trades (Spot LONG-only recommended)")
    args = parser.parse_args()

    setup_logging(also_console=True)

    cfg = load_config()
    # Force safe canonical mode for backtests
    cfg["mode"] = "backtest"
    cfg["paper_mode"] = True
    cfg["allow_live_trading"] = False
    cfg["coin_overrides"] = build_coin_overrides(os.path.join(ROOT, "config"))

    coins = [c.strip().upper() for c in args.coins.split(",") if c.strip()] if args.coins else None

    out_path = run_backtest(
        cfg,
        days=args.days,
        coins=coins,
        out_dir=args.out,
        allow_shorts=(not args.no_shorts),
    )
    print(f"Backtest finished. Results in: {out_path}")


if __name__ == "__main__":
    main()
