# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path
import csv
import re
import json
from typing import Dict, Tuple


def _to_bool(x) -> bool:
    s = str(x).strip().lower()
    return s in {"1", "true", "yes", "y", "on"}


def _to_float(x, default: float) -> float:
    try:
        return float(str(x).strip())
    except Exception:
        return default


def _to_int(x, default: int) -> int:
    try:
        return int(float(str(x).strip()))
    except Exception:
        return default


def _parse_range(s: str) -> Tuple[float, float]:
    s = str(s).strip().replace(",", ".")
    s = s.replace("–", "-").replace("—", "-")
    s = re.sub(r"\s+", "", s)
    if "-" in s:
        a, b = s.split("-", 1)
        return float(a), float(b)
    v = float(s)
    return v, v


def _mid(a: float, b: float) -> float:
    return (a + b) / 2.0


def aggression_to_rsi_levels(aggression: int) -> Tuple[float, float]:
    a = max(1, min(10, int(aggression)))
    os_level = 30.0 + (a * 1.5)
    ob_level = 70.0 - (a * 1.5)
    return os_level, ob_level


def build_coin_overrides(config_dir: str | Path, tp_sl_policy: str = "mid", profile: str | None = None) -> Dict[str, dict]:
    """Merge coin_settings.csv + coin_strategy_matrix.csv into cfg['coin_overrides'].
    The existing TEMTO engine/backtest already expects keys like:
      baseLong60/baseLong240/baseShort60/baseShort240, sl_pct, tp_pct,
      use_ema200_filter/use_macd_filter, atr_sl_factor (optional)
    We map the matrix into those keys WITHOUT rewriting strategy logic.
    """
    cdir = Path(config_dir)

    settings: Dict[str, dict] = {}
    p_settings = cdir / "coin_settings.csv"
    if p_settings.exists():
        with p_settings.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sym = (row.get("Coin") or "").strip().upper()
                if not sym:
                    continue
                sl_min, sl_max = _parse_range(row.get("Beste SL (%)", "3.35"))
                tp_min, tp_max = _parse_range(row.get("Beste TP (%)", "8.25"))
                if (tp_sl_policy or "mid").lower() == "min":
                    sl_pct, tp_pct = sl_min, tp_min
                elif (tp_sl_policy or "mid").lower() == "max":
                    sl_pct, tp_pct = sl_max, tp_max
                else:
                    sl_pct, tp_pct = _mid(sl_min, sl_max), _mid(tp_min, tp_max)

                settings[sym] = {
                    "baseLong60": _to_float(row.get("Long 60min"), 45.0),
                    "baseLong240": _to_float(row.get("Long 240min"), 45.0),
                    "baseShort60": _to_float(row.get("Short 60min"), 70.0),
                    "baseShort240": _to_float(row.get("Short 240min"), 70.0),
                    "sl_pct": float(sl_pct),
                    "tp_pct": float(tp_pct),
                }

    matrix: Dict[str, dict] = {}
    p_matrix = cdir / "coin_strategy_matrix.csv"
    if p_matrix.exists():
        with p_matrix.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sym = (row.get("coin") or row.get("Coin") or "").strip().upper()
                if not sym:
                    continue
                aggression = _to_int(row.get("aggression", 5), 5)

                # Optional global profile override (Aggressiv/Normal/Konservativ/OPTIMIZED 2026)
                # - aggressive: more trades (higher oversold threshold)
                # - conservative: fewer trades (lower oversold threshold)
                if profile:
                    p = str(profile).strip().lower()
                    if p in {"aggressiv", "aggressive", "more", "high"}:
                        aggression = min(10, aggression + 3)
                    elif p in {"konservativ", "conservative", "less", "low"}:
                        aggression = max(1, aggression - 3)
                    elif p in {"normal", "default", "mid"}:
                        pass
                os_level, ob_level = aggression_to_rsi_levels(aggression)

                matrix[sym] = {
                    # Map aggression-driven RSI levels into engine thresholds (acts as dynamic OS/OB)
                    "baseLong60": float(os_level),
                    "baseLong240": float(os_level),
                    "baseShort60": float(ob_level),
                    "baseShort240": float(ob_level),

                    # Filters (engine already supports these cfg keys)
                    "use_ema200_filter": _to_bool(row.get("use_ema200_4h", 1)),
                    "use_macd_filter": _to_bool(row.get("use_macd", 0)),

                    # ATR stop factor (engine expects atr_sl_factor)
                    "use_atr_sl": True,
                    "atr_sl_factor": _to_float(row.get("atr_mult", 2.3), 2.3),

                    # Trade management (engine already has these keys from prior work; safe to include)
                    "partial_exit_rsi": _to_float(row.get("partial_exit_rsi", 52.0), 52.0),
                    "partial_exit_frac": _to_float(row.get("partial_exit_frac", 0.50), 0.50),
                    "be_trigger_pct": _to_float(row.get("be_trigger_pct", 2.0), 2.0),
                    "be_fee_buffer_pct": _to_float(row.get("be_fee_buffer_pct", 0.10), 0.10),
                    "required_signals": _to_int(row.get("required_signals", 2), 2),
                }

    out: Dict[str, dict] = {}
    for sym in sorted(set(settings) | set(matrix)):
        ov: dict = {}
        ov.update(settings.get(sym, {}))
        ov.update(matrix.get(sym, {}))

        # --- Compatibility layer ---
        # Backtest expects bLong*/bShort* keys, while engine historically used baseLong*/baseShort*.
        # Keep BOTH so GUI, backtest, and engine share one config source.
        for a, b in (
            ("bLong60", "baseLong60"),
            ("bLong240", "baseLong240"),
            ("bShort60", "baseShort60"),
            ("bShort240", "baseShort240"),
        ):
            if a not in ov and b in ov:
                ov[a] = ov[b]

        # required_signals should never exceed the number of enabled signals,
        # otherwise the strategy can produce 0 trades for long periods.
        # We count RSI as always-on, and add MACD if enabled.
        try:
            enabled = 1 + (1 if bool(ov.get("use_macd_filter", False)) else 0)
            rs = int(float(ov.get("required_signals", 1)))
            ov["required_signals"] = max(1, min(rs, enabled))
        except Exception:
            ov["required_signals"] = 1


        # Backtest runner expects bLong*/bShort* keys; engine supports both.
        for a, b in (("baseLong60","bLong60"),("baseLong240","bLong240"),("baseShort60","bShort60"),("baseShort240","bShort240")):
            if a in ov and b not in ov:
                ov[b] = ov[a]
        out[sym] = ov

    # --- v4.6: merge user coin overrides (authored via GUI) on top of matrix defaults ---
    try:
        _cfg_dir = Path(config_dir)
        _user_dir = _cfg_dir.parent / "user_data"
        if profile:
            _fname = f"coin_overrides_{profile}.json"
        else:
            _fname = "coin_overrides.json"
        _p = _user_dir / _fname
        if _p.exists():
            with open(_p, "r", encoding="utf-8") as _f:
                _user_overrides = json.load(_f) or {}
            def _deep_merge(a, b):
                if isinstance(a, dict) and isinstance(b, dict):
                    outm = dict(a)
                    for k, v in b.items():
                        outm[k] = _deep_merge(outm.get(k), v)
                    return outm
                return b
            if isinstance(_user_overrides, dict):
                for _coin, _ov in _user_overrides.items():
                    if not isinstance(_coin, str):
                        continue
                    _c = _coin.strip().upper()
                    if not _c:
                        continue
                    out[_c] = _deep_merge(out.get(_c, {}), _ov if isinstance(_ov, dict) else {})
    except Exception:
        # Never crash override building due to user-data parsing issues
        pass

    return out
