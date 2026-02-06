# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import os
import logging
from typing import Any, Dict

from cryptovision_temto.core.constants import CONFIG_FILE, DEFAULT_CONFIG

logger = logging.getLogger(__name__)


def deep_merge(default: dict, loaded: dict) -> dict:
    """
    Recursively merges dicts, where loaded values override defaults.
    """
    result = dict(default)
    for k, v in (loaded or {}).items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            result[k] = deep_merge(result[k], v)
        else:
            result[k] = v
    return result




def validate_config(cfg: Dict[str, Any]) -> None:
    """Basic config validation to fail fast with clear errors."""
    # Required keys
    required = ["use_adaptive_rsi", "coin_overrides"]
    for k in required:
        if k not in cfg:
            raise ValueError(f"Missing config key: {k}")

    if not isinstance(cfg["use_adaptive_rsi"], bool):
        raise TypeError("use_adaptive_rsi must be boolean")


    # Unified mode validation
    mode = str(cfg.get("mode", "")).strip().lower()
    if mode not in {"backtest", "paper", "live"}:
        raise ValueError('mode must be one of: "backtest", "paper", "live"')
    


    # Live-mode safety requirements (fail fast)
    if mode == "live":
        provider = str(cfg.get("execution_provider", "pionex")).strip().lower()
        if provider == "binance":
            api_key = str(cfg.get("binance_api_key", "") or os.environ.get("BINANCE_API_KEY", "")).strip()
            api_secret = str(cfg.get("binance_api_secret", "") or os.environ.get("BINANCE_API_SECRET", "")).strip()
            if not api_key or not api_secret:
                raise ValueError("LIVE requires Binance API key+secret (binance_api_key/binance_api_secret or ENV BINANCE_API_KEY/BINANCE_API_SECRET)")
        else:
            bots = (cfg.get("pionex_futures_bots", {}) or {})
            enabled = [sym for sym, b in bots.items() if isinstance(b, dict) and bool(b.get("enabled", False))]
            if not enabled:
                raise ValueError("LIVE requires at least one enabled Pionex bot in pionex_futures_bots")
            for sym in enabled:
                b = bots.get(sym, {}) or {}
                if not str(b.get("url", "")).strip() or not str(b.get("signal_type", "")).strip():
                    raise ValueError(f"LIVE Pionex bot {sym} missing url/signal_type")

    coin_overrides = cfg.get("coin_overrides", {})
    if not isinstance(coin_overrides, dict):
        raise TypeError("coin_overrides must be a dict")

    for coin, vals in coin_overrides.items():
        if not isinstance(vals, dict):
            raise TypeError(f"{coin}: override must be a dict")
        for key in ["bLong60", "bLong240", "bShort60", "bShort240"]:
            if key not in vals:
                raise ValueError(f"{coin}: missing {key}")
            v = vals[key]
            if not isinstance(v, (int, float)):
                raise TypeError(f"{coin}: {key} must be a number")
            if not (0 < float(v) < 100):
                raise ValueError(f"{coin}: {key} must be between 0 and 100")


        # Optional SL/TP validation (supports multiple key names)
        sl_keys = ["sl_pct", "stop_loss_pct", "sl"]
        tp_keys = ["tp_pct", "take_profit_pct", "tp"]

        def _get_first(keys):
            for kk in keys:
                if kk in vals:
                    return kk, vals[kk]
            return None, None

        sl_k, sl_v = _get_first(sl_keys)
        tp_k, tp_v = _get_first(tp_keys)

        if sl_k is not None:
            if not isinstance(sl_v, (int, float)):
                raise TypeError(f"{coin}: {sl_k} must be a number")
            sl_f = float(sl_v)
            # Stability: don't crash on user configs; normalize instead.
            # Convention: <= 0 disables SL; values above max clamp to max.
            if sl_f <= 0:
                logger.warning("%s: %s=%s disables SL (<=0). Removing key.", coin, sl_k, sl_v)
                try:
                    del vals[sl_k]
                except Exception:
                    vals[sl_k] = None
            elif sl_f < 0.1:
                logger.warning("%s: %s=%s below 0.1%%. Clamping to 0.1%%.", coin, sl_k, sl_v)
                vals[sl_k] = 0.1
            elif sl_f > 50.0:
                logger.warning("%s: %s=%s above 50%%. Clamping to 50%%.", coin, sl_k, sl_v)
                vals[sl_k] = 50.0

        if tp_k is not None:
            if not isinstance(tp_v, (int, float)):
                raise TypeError(f"{coin}: {tp_k} must be a number")
            tp_f = float(tp_v)
            # Convention: <= 0 disables TP; values above max clamp to max.
            if tp_f <= 0:
                logger.warning("%s: %s=%s disables TP (<=0). Removing key.", coin, tp_k, tp_v)
                try:
                    del vals[tp_k]
                except Exception:
                    vals[tp_k] = None
            elif tp_f < 0.1:
                logger.warning("%s: %s=%s below 0.1%%. Clamping to 0.1%%.", coin, tp_k, tp_v)
                vals[tp_k] = 0.1
            elif tp_f > 200.0:
                logger.warning("%s: %s=%s above 200%%. Clamping to 200%%.", coin, tp_k, tp_v)
                vals[tp_k] = 200.0
        # Optional RSI length hard bounds (if present)
        if "rsi_len" in vals:
            rl = vals["rsi_len"]
            if not isinstance(rl, int):
                raise TypeError(f"{coin}: rsi_len must be int")
            if not (2 <= rl <= 100):
                raise ValueError(f"{coin}: rsi_len must be between 2 and 100")


def load_config(path: str = CONFIG_FILE) -> Dict[str, Any]:
    loaded: Dict[str, Any] = {}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f) or {}
        except Exception:
            loaded = {}

    cfg = deep_merge(DEFAULT_CONFIG, loaded)


    # --- Canonical mode normalization (backwards compatible) ---
    # Supported: backtest | paper | live
    # If mode is missing, derive from legacy keys:
    #   - paper_mode=True -> paper
    #   - paper_mode=False and allow_live_trading=True -> live
    #   - otherwise -> paper (safe)
    mode = str(cfg.get("mode", "")).strip().lower()
    if not mode:
        if bool(cfg.get("paper_mode", True)):
            mode = "paper"
        elif bool(cfg.get("allow_live_trading", False)):
            mode = "live"
        else:
            mode = "paper"
        cfg["mode"] = mode

    # Derive legacy flags from canonical mode (so older code keeps working)
    if mode == "backtest":
        cfg["paper_mode"] = True
        cfg["allow_live_trading"] = False
    elif mode == "paper":
        cfg["paper_mode"] = True
        cfg["allow_live_trading"] = False
    elif mode == "live":
        cfg["paper_mode"] = False
        cfg["allow_live_trading"] = True

    # Ensure keys exist (hardening)
    cfg.setdefault("pionex_futures", DEFAULT_CONFIG.get("pionex_futures", {}))
    cfg.setdefault("pionex_futures_bots", {})
    cfg.setdefault("coin_overrides", {})
    cfg.setdefault("coins", DEFAULT_CONFIG.get("coins", {}))

    cfg.setdefault("chart_show_ema", True)
    cfg.setdefault("table_show_rsi_colors", True)
    cfg.setdefault("chart_show_rsi", True)
    cfg.setdefault("chart_show_macd", True)
    cfg.setdefault("use_atr_sl", False)
    cfg.setdefault("atr_sl_factor", 1.2)
    cfg.setdefault("use_atr_tp", False)
    cfg.setdefault("atr_tp_factor", 2.0)
    
    # --- Matrix / coin settings integration (pre-validation) ---
    # Build coin_overrides from config CSVs (if present) and merge with any JSON overrides.
    try:
        from pathlib import Path as _Path
        from cryptovision_temto.core.strategy_matrix import build_coin_overrides as _build_coin_overrides

        _root_dir = _Path(path).resolve().parent
        _config_dir = _root_dir / "config"
        _matrix_overrides = _build_coin_overrides(_config_dir)

        # Merge: matrix provides defaults; JSON overrides win last
        merged_overrides: Dict[str, Any] = {}
        for _coin, _base in (_matrix_overrides or {}).items():
            merged_overrides[_coin] = deep_merge(_base, cfg.get("coin_overrides", {}).get(_coin, {}))

        # keep coins that only exist in JSON overrides too
        for _coin, _ov in (cfg.get("coin_overrides", {}) or {}).items():
            if _coin not in merged_overrides:
                merged_overrides[_coin] = _ov

        cfg["coin_overrides"] = merged_overrides
    except Exception:
        # Do not hard-fail here; validation will surface issues clearly.
        pass

    # Ensure every enabled coin has a complete override with required keys
    defaults = {
        "bLong60": 45.0,
        "bLong240": 45.0,
        "bShort60": 70.0,
        "bShort240": 70.0,
        "sl_pct": 3.0,
        "tp_pct": 8.0,
    }
    try:
        coins_cfg = cfg.get("coins", {}) if isinstance(cfg, dict) else {}
        enabled = []
        if isinstance(coins_cfg, dict):
            for _sym, _meta in coins_cfg.items():
                if isinstance(_meta, dict) and _meta.get("enabled", False):
                    enabled.append(str(_sym).upper())
        ov = cfg.get("coin_overrides", {})
        if not isinstance(ov, dict):
            ov = {}
            cfg["coin_overrides"] = ov
        for _sym in enabled:
            cur = ov.get(_sym)
            if not isinstance(cur, dict):
                cur = {}
                ov[_sym] = cur
            for k, v in defaults.items():
                cur.setdefault(k, v)
    except Exception:
        pass

    validate_config(cfg)
    return cfg


def save_config(cfg: Dict[str, Any], path: str = CONFIG_FILE) -> None:
    """
    Safe config save:
      - write to temp file
      - keep previous as .bak
      - atomic replace (os.replace)
    """
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)

    # Backup current file first
    if os.path.exists(path):
        try:
            bak_path = path + ".bak"
            # overwrite bak (latest backup wins)
            with open(path, "rb") as src, open(bak_path, "wb") as dst:
                dst.write(src.read())
        except Exception:
            # Never block saving due to backup problems
            pass

    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())

    os.replace(tmp_path, path)