# -*- coding: utf-8 -*-
from __future__ import annotations

r"""
TEMTO v2 – Unified launcher (Windows, src-layout)

Usage:
  cd C:\cryptovision_temto_v2
  python scripts\run_engine.py gui
  python scripts\run_engine.py backtest --days 30 --coins BTCUSDT,ETHUSDT
  python scripts\run_engine.py walkforward --coins BTCUSDT,ETHUSDT --start 2024-01-01 --end 2025-01-01
"""

import argparse
import sys
import inspect
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def _to_ms(s: str) -> int:
    s = str(s).strip()
    if s.isdigit():
        return int(s)

    if len(s) == 10 and s[4] == "-" and s[7] == "-":
        dt = datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)

    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def _load_cfg_with_matrix() -> dict:
    from cryptovision_temto.core.config import load_config
    cfg = load_config()

    try:
        from cryptovision_temto.core.strategy_matrix import build_coin_overrides
        cfg["coin_overrides"] = build_coin_overrides(ROOT / "config")
    except Exception:
        cfg.setdefault("coin_overrides", {})

    return cfg


def _resolve_schema_path(user_path: str | None) -> Path:
    """
    Find an existing walkforward schema SQL.
    Tries user path first, then common candidates.
    """
    candidates: list[Path] = []

    if user_path:
        p = Path(user_path)
        if not p.is_absolute():
            p = ROOT / p
        candidates.append(p)

    candidates += [
        ROOT / "config" / "walkforward_schema.sql",
        ROOT / "config" / "schema.sql",
        ROOT / "schema_walkforward.sql",
        ROOT / "schema.sql",
        ROOT / "config" / "schema" / "walkforward.sql",
    ]

    for p in candidates:
        if p.exists() and p.is_file():
            return p

    msg = "Schema SQL not found. Tried:\n" + "\n".join(f" - {p}" for p in candidates)
    raise SystemExit(msg)


def _start_gui(cfg: dict) -> None:
    """
    Robust GUI bootstrap:
    - imports cryptovision_temto.gui.app module
    - tries to find an app class with a run() method
    - supports different class names (CryptoVisionApp, TEMTOApp, etc.)
    """
    import importlib

    mod = importlib.import_module("cryptovision_temto.gui.app")

    # Preferred names first
    preferred = ["CryptoVisionApp", "CryptoVisionTEMTOApp", "TemtoApp", "App"]
    for name in preferred:
        cls = getattr(mod, name, None)
        if inspect.isclass(cls) and hasattr(cls, "run"):
            app = cls()
            # ensure config injected if the class expects it
            try:
                setattr(app, "config", cfg)
            except Exception:
                pass
            app.run()
            return

    # Fallback: any class that looks like an App (has run)
    for name, obj in inspect.getmembers(mod, inspect.isclass):
        if obj.__module__ != mod.__name__:
            continue
        if hasattr(obj, "run"):
            app = obj()
            try:
                setattr(app, "config", cfg)
            except Exception:
                pass
            app.run()
            return

    # Fallback: if module defines main(), call it
    fn = getattr(mod, "main", None)
    if callable(fn):
        fn()
        return

    raise SystemExit(
        "GUI entrypoint not found in cryptovision_temto.gui.app.\n"
        "Expected a class with .run() (e.g., CryptoVisionApp) or a main() function."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="TEMTO v2 unified launcher")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("gui", help="Start GUI")

    p_bt = sub.add_parser("backtest", help="Run backtest (CLI)")
    p_bt.add_argument("--days", type=int, default=30)
    p_bt.add_argument("--coins", type=str, default="", help="Comma-separated symbols, e.g. BTCUSDT,ETHUSDT")
    p_bt.add_argument("--out", type=str, default="backtest_results")
    p_bt.add_argument("--allow-shorts", action="store_true")

    p_wf = sub.add_parser("walkforward", help="Run walkforward (SQLite)")
    p_wf.add_argument("--coins", type=str, default="", help="Comma-separated symbols, e.g. BTCUSDT,ETHUSDT")
    p_wf.add_argument("--db", type=str, default=str(ROOT / "data" / "walkforward.sqlite"))
    p_wf.add_argument("--schema", type=str, default="", help="Optional path to schema SQL (auto-detected if empty)")
    p_wf.add_argument("--strategy-id", type=str, default="temto_v2")
    p_wf.add_argument("--schema-version", type=str, default="v1")
    p_wf.add_argument("--start", type=str, required=True)
    p_wf.add_argument("--end", type=str, required=True)
    p_wf.add_argument("--days-oos", type=int, default=None)

    args = parser.parse_args()

    from cryptovision_temto.core.logging_setup import setup_logging

    if args.cmd == "gui":
        setup_logging("gui.log", also_console=True)
        cfg = _load_cfg_with_matrix()
        _start_gui(cfg)
        return

    if args.cmd == "backtest":
        setup_logging("backtest.log", also_console=True)
        cfg = _load_cfg_with_matrix()

        coins = [c.strip().upper() for c in args.coins.split(",") if c.strip()] if args.coins else None

        from cryptovision_temto.backtest.runner import run_backtest

        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)

        out_path = run_backtest(
            cfg,
            days=int(args.days),
            coins=coins,
            out_dir=str(out_dir),
            allow_shorts=bool(args.allow_shorts),
        )
        print(f"Backtest finished. Output: {out_path}")
        return

    if args.cmd == "walkforward":
        setup_logging("walkforward.log", also_console=True)
        cfg = _load_cfg_with_matrix()

        if args.coins.strip():
            symbols = [c.strip().upper() for c in args.coins.split(",") if c.strip()]
        else:
            coins_cfg = cfg.get("coins", {}) or {}
            symbols = [k for k, v in coins_cfg.items() if isinstance(v, dict) and v.get("enabled", False)]
        if not symbols:
            raise SystemExit("No symbols selected. Use --coins or enable coins in config.")

        cfg_coin_params = {s: (cfg.get("coin_overrides", {}) or {}).get(s, {}) for s in symbols}

        db_path = Path(args.db)
        if not db_path.is_absolute():
            db_path = ROOT / db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)

        schema_path = _resolve_schema_path(args.schema if args.schema.strip() else None)

        from cryptovision_temto.walkforward.runner import run_walkforward, WFConfig, Gates

        run_walkforward(
            db_path=str(db_path),
            schema_sql_path=str(schema_path),
            strategy_id=str(args.strategy_id),
            schema_version=str(args.schema_version),
            symbols=symbols,
            cfg_coin_params=cfg_coin_params,
            start_ms=_to_ms(args.start),
            end_ms=_to_ms(args.end),
            wf_cfg=WFConfig(),
            gates=Gates(),
            days_for_oos=args.days_oos,
            rsi_len=int(cfg.get("rsi_len", 14)),
        )
        return


if __name__ == "__main__":
    main()
