# -*- coding: utf-8 -*-
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Any

import numpy as np
import pandas as pd

from cryptovision_temto.core.constants import COIN_PARAMS, DEFAULT_PARAMS
from cryptovision_temto.core.models import CoinData
from cryptovision_temto.ta.indicators import TA


def ts_ms_to_dt(ms: int) -> datetime:
    return datetime.utcfromtimestamp(ms / 1000.0)


def make_signal_id(ticker: str, event: str, candle_close_time_ms: int) -> str:
    """Deterministische Signal-ID (für Deduplizierung & Auditing)."""
    return f"{str(ticker).upper()}:{str(event).upper()}:{int(candle_close_time_ms)}"


@dataclass
class ComputeResult:
    event: Optional[str]  # LONG/EXIT_LONG/None (SHORT disabled for Spot)
    signal_id: str
    candle_close_time_ms: int
    confirmed_close: float
    confirmed_high: float
    confirmed_low: float


def klines_to_df(klines: list) -> pd.DataFrame:
    cols = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_vol"]
    data = []
    for k in klines:
        data.append(
            [
                int(k[0]),
                float(k[1]),
                float(k[2]),
                float(k[3]),
                float(k[4]),
                float(k[5]),
                int(k[6]),
                float(k[7]),
            ]
        )
    return pd.DataFrame(data, columns=cols)


def parse_start_from_utc(s: str) -> datetime:
    try:
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return datetime(2024, 12, 4, 0, 0, 0)


def _get_override_params(cfg: dict, ticker: str) -> dict:
    return (cfg.get("coin_overrides", {}) or {}).get(ticker, {}) or {}


def _normalize_params(default_params: dict, coin_params: dict, ov: dict) -> dict:
    """
    Unterstützt beide Key-Schemata:
      - baseLong60/baseShort60/... (alt)
      - bLong60/bShort60/...       (GUI)
      - sl/tp (alt)
      - sl_pct/tp_pct (GUI)
    """
    params = dict(default_params)
    params.update(coin_params or {})

    # thresholds: prefer GUI keys if present
    if "bLong60" in ov:
        params["baseLong60"] = float(ov["bLong60"])
    if "bShort60" in ov:
        params["baseShort60"] = float(ov["bShort60"])
    if "bLong240" in ov:
        params["baseLong240"] = float(ov["bLong240"])
    if "bShort240" in ov:
        params["baseShort240"] = float(ov["bShort240"])

    # allow old keys too
    if "baseLong60" in ov:
        params["baseLong60"] = float(ov["baseLong60"])
    if "baseShort60" in ov:
        params["baseShort60"] = float(ov["baseShort60"])
    if "baseLong240" in ov:
        params["baseLong240"] = float(ov["baseLong240"])
    if "baseShort240" in ov:
        params["baseShort240"] = float(ov["baseShort240"])

    # sl/tp: allow GUI keys
    if "sl_pct" in ov:
        params["sl"] = float(ov["sl_pct"])
    if "tp_pct" in ov:
        params["tp"] = float(ov["tp_pct"])

    # sl/tp aliases
    if "stop_loss_pct" in ov:
        params["sl"] = float(ov["stop_loss_pct"])
    if "take_profit_pct" in ov:
        params["tp"] = float(ov["take_profit_pct"])

    # sl/tp: allow old keys
    if "sl" in ov:
        params["sl"] = float(ov["sl"])
    if "tp" in ov:
        params["tp"] = float(ov["tp"])

    return params


def compute_one_coin(api: Any, cfg: dict, coin: CoinData) -> Optional[ComputeResult]:
    """
    Fetch klines and update coin state in-place.
    api muss nur .get_klines(symbol, interval, limit=...) anbieten.
    Returns ComputeResult containing event if any.
    """
    coin.error = None

    try:
        limit_15m = int(cfg.get("kline_limit_15m", 800))
        limit_1h = int(cfg.get("kline_limit_1h", 500))
        limit_4h = int(cfg.get("kline_limit_4h", 500))

        # Defensive: API muss existieren
        if api is None or not hasattr(api, "get_klines"):
            coin.error = "API Fehler: get_klines fehlt"
            return None

        k15 = None
        try:
            k15 = api.get_klines(coin.ticker, "15m", limit=limit_15m)
        except Exception:
            k15 = None

        k1 = api.get_klines(coin.ticker, "1h", limit=limit_1h)
        k4 = api.get_klines(coin.ticker, "4h", limit=limit_4h)
        if not k1 or not k4:
            coin.error = "Klines Fehler"
            return None

        df15 = None
        if k15:
            try:
                df15 = klines_to_df(k15).sort_values("open_time").reset_index(drop=True)
            except Exception:
                df15 = None

        df1 = klines_to_df(k1).sort_values("open_time").reset_index(drop=True)
        df4 = klines_to_df(k4).sort_values("open_time").reset_index(drop=True)

        # confirmed candle indices need at least 4 rows
        if len(df1) < 4 or len(df4) < 4:
            coin.error = "Zu wenig Daten"
            return None

        ov = _get_override_params(cfg, coin.ticker)
        rsi_len = int(ov.get("rsi_len", cfg.get("rsi_len", 14)))

        atr_len = int(cfg.get("atr_len", 14))
        atr_sma_len = int(cfg.get("atr_sma_len", 200))
        macd_fast = int(cfg.get("macd_fast", 12))
        macd_slow = int(cfg.get("macd_slow", 26))
        macd_sig = int(cfg.get("macd_signal", 9))

        closes1 = df1["close"].to_numpy(dtype="float64")
        highs1 = df1["high"].to_numpy(dtype="float64")
        lows1 = df1["low"].to_numpy(dtype="float64")

        closes4 = df4["close"].to_numpy(dtype="float64")
        highs4 = df4["high"].to_numpy(dtype="float64")
        lows4 = df4["low"].to_numpy(dtype="float64")

        # indicators
        rsi60 = TA.rsi_wilder(closes1, rsi_len)
        macd60, sig60, hist60 = TA.macd(closes1, macd_fast, macd_slow, macd_sig)
        atr60 = TA.atr(highs1, lows1, closes1, atr_len)
        atr60_sma = TA.sma(atr60, atr_sma_len)

        rsi240 = TA.rsi_wilder(closes4, rsi_len)
        macd240, sig240, hist240 = TA.macd(closes4, macd_fast, macd_slow, macd_sig)
        atr240 = TA.atr(highs4, lows4, closes4, atr_len)
        atr240_sma = TA.sma(atr240, atr_sma_len)

        # confirmed candle: -2 (avoid unfinished)
        i1, p1 = -2, -3
        i4, p4 = -2, -3

        # update coin state
        coin.rsi60 = float(rsi60[i1]) if not np.isnan(rsi60[i1]) else np.nan
        coin.rsi240 = float(rsi240[i4]) if not np.isnan(rsi240[i4]) else np.nan

        coin.macd60 = float(macd60[i1]) if not np.isnan(macd60[i1]) else np.nan
        coin.macdSig60 = float(sig60[i1]) if not np.isnan(sig60[i1]) else np.nan
        coin.macdHist60 = float(hist60[i1]) if not np.isnan(hist60[i1]) else np.nan

        coin.macd240 = float(macd240[i4]) if not np.isnan(macd240[i4]) else np.nan
        coin.macdSig240 = float(sig240[i4]) if not np.isnan(sig240[i4]) else np.nan
        coin.macdHist240 = float(hist240[i4]) if not np.isnan(hist240[i4]) else np.nan

        # params (DEFAULT + COIN + overrides)
        params = _normalize_params(DEFAULT_PARAMS, COIN_PARAMS.get(coin.ticker, {}), ov)

        # adaptive thresholds (optional)
        use_adapt = bool(cfg.get("use_adaptive_rsi", False))
        strength = float(cfg.get("adaptive_strength", 10.0))

        def adaptive(base_long, base_short, atr_v, atr_sma_v):
            if (not use_adapt) or np.isnan(atr_v) or np.isnan(atr_sma_v) or atr_sma_v == 0:
                return float(base_long), float(base_short), np.nan
            vr = float(atr_v / atr_sma_v)
            delta = strength * (vr - 1.0)
            delta = max(-strength, min(strength, delta))
            return float(base_long + delta), float(base_short - delta), vr

        long60, short60, _vr60 = adaptive(params["baseLong60"], params["baseShort60"], atr60[i1], atr60_sma[i1])
        long240, short240, _vr240 = adaptive(params["baseLong240"], params["baseShort240"], atr240[i4], atr240_sma[i4])

        # ---- Aggression profile offsets (optional) ----
        # Profiles are configured in cryptovision_temto_config.json under key "profiles".
        # Each profile may provide per-timeframe RSI threshold offsets:
        #   {"rsi_offset60": +5, "rsi_offset240": +5}
        # Positive offsets allow entries at higher RSI values (more aggressive).
        profile_name = str((ov or {}).get("profile") or cfg.get("aggression_profile", "Normal"))
        profiles = (cfg.get("profiles", {}) or {})
        prof = (profiles.get(profile_name, {}) or {})
        try:
            off60 = float(prof.get("rsi_offset60", 0.0))
        except Exception:
            off60 = 0.0
        try:
            off240 = float(prof.get("rsi_offset240", 0.0))
        except Exception:
            off240 = 0.0

        # Store base thresholds BEFORE profile is applied (for UI transparency)
        try:
            coin.baseLongThr60 = float(long60)
            coin.baseShortThr60 = float(short60)
            coin.baseLongThr240 = float(long240)
            coin.baseShortThr240 = float(short240)
        except Exception:
            pass

        # Store profile metadata (for UI transparency)
        try:
            coin.profile_name = str(profile_name)
            coin.profile_off60 = float(off60)
            coin.profile_off240 = float(off240)
        except Exception:
            pass

        long60 = float(long60 + off60)
        long240 = float(long240 + off240)
        # Keep thresholds in a sane range
        long60 = max(1.0, min(99.0, long60))
        long240 = max(1.0, min(99.0, long240))

        coin.longThr60, coin.shortThr60 = float(long60), float(short60)
        coin.longThr240, coin.shortThr240 = float(long240), float(short240)

        # --- WHY panel lines (GUI) ---
        try:
            why: list[str] = []
            why.append(f"Profil: {profile_name} (off60={off60:+.1f}, off240={off240:+.1f})")
            why.append(f"Thr60: {coin.baseLongThr60:.1f}→{coin.longThr60:.1f} | Thr240: {coin.baseLongThr240:.1f}→{coin.longThr240:.1f}")
            why.append(f"RSI60={coin.rsi60:.1f}  RSI240={coin.rsi240:.1f}")
            why.append(f"MACD CrossUp 60={bool(macdCrossUp60)}  240={bool(macdCrossUp240)}")
            why.append(f"MACD CrossDn 60={bool(macdCrossDown60)}  240={bool(macdCrossDown240)}")

            if coin.position == "NONE":
                cond60 = (macdCrossUp60 and (not np.isnan(r60_now)) and (r60_now < coin.longThr60))
                cond240 = (macdCrossUp240 and (not np.isnan(r240_now)) and (r240_now < coin.longThr240))
                why.append("— Entry Checks (LONG) —")
                why.append(f"1h: crossUp={bool(macdCrossUp60)} & RSI60<{coin.longThr60:.1f} => {bool(cond60)}")
                why.append(f"4h: crossUp={bool(macdCrossUp240)} & RSI240<{coin.longThr240:.1f} => {bool(cond240)}")
                if not in_date_range:
                    why.append("BLOCK: start_from_utc (Date Range)")
                if not macdCrossUp60 and not macdCrossUp240:
                    why.append("BLOCK: kein MACD CrossUp (1h/4h)")
                else:
                    if macdCrossUp60 and (np.isnan(r60_now) or not (r60_now < coin.longThr60)):
                        why.append("BLOCK: RSI60 nicht unter Schwelle")
                    if macdCrossUp240 and (np.isnan(r240_now) or not (r240_now < coin.longThr240)):
                        why.append("BLOCK: RSI240 nicht unter Schwelle")
            else:
                why.append("— Exit Checks —")
                why.append(f"Exit LONG via MACD CrossDown: {bool(exitLong)}")
            coin.why_lines = why
        except Exception:
            pass

        # MACD crosses
        macdCrossUp60 = TA.cross_up(macd60[p1], macd60[i1], sig60[p1], sig60[i1])
        macdCrossDown60 = TA.cross_down(macd60[p1], macd60[i1], sig60[p1], sig60[i1])
        macdCrossUp240 = TA.cross_up(macd240[p4], macd240[i4], sig240[p4], sig240[i4])
        macdCrossDown240 = TA.cross_down(macd240[p4], macd240[i4], sig240[p4], sig240[i4])

        start_from = parse_start_from_utc(cfg.get("start_from_utc", "2024-12-04 00:00:00"))
        confirmed_ct = int(df1["close_time"].iloc[i1])
        in_date_range = ts_ms_to_dt(confirmed_ct) >= start_from

        # ---- Phase 1 Safety/Risk Layer (entries only) ----
        # Global kill-switch blocks NEW entries (exits remain allowed).
        kill_global = bool(cfg.get("kill_switch", False))
        kill_coin = bool(ov.get("kill_switch", False))
        entries_blocked_kill = bool(kill_global or kill_coin)

        # Cooldown blocks repeated entries after a signal (per coin).
        cooldown_min = float(cfg.get("signal_cooldown_minutes", 60))
        cooldown_ms = int(max(0.0, cooldown_min) * 60.0 * 1000.0)
        last_sig_ct = getattr(coin, "last_signal_candle_ms", None)
        entries_blocked_cooldown = False
        if isinstance(last_sig_ct, int) and cooldown_ms > 0:
            if (confirmed_ct - last_sig_ct) < cooldown_ms:
                entries_blocked_cooldown = True

        # Dedupe: never emit the same event twice for the same confirmed candle.
        last_sig_id = getattr(coin, "last_signal_id", "") or ""

        confirmed_close = float(df1["close"].iloc[i1])
        confirmed_high = float(df1["high"].iloc[i1])
        confirmed_low = float(df1["low"].iloc[i1])

        r60_now = coin.rsi60
        r240_now = coin.rsi240

        # Entry conditions
        longSignal = (in_date_range and coin.position == "NONE") and (not entries_blocked_kill) and (not entries_blocked_cooldown) and (
            (macdCrossUp60 and (not np.isnan(r60_now)) and (r60_now < coin.longThr60)) or
            (macdCrossUp240 and (not np.isnan(r240_now)) and (r240_now < coin.longThr240))
        )
        shortSignal = (in_date_range and coin.position == "NONE") and (not entries_blocked_kill) and (not entries_blocked_cooldown) and (
            (macdCrossDown60 and (not np.isnan(r60_now)) and (r60_now > coin.shortThr60)) or
            (macdCrossDown240 and (not np.isnan(r240_now)) and (r240_now > coin.shortThr240))
        )


        exitLong = (coin.position == "LONG") and (macdCrossDown60 or macdCrossDown240)
        exitShort = (coin.position == "SHORT") and (macdCrossUp60 or macdCrossUp240)

        # ---- WHY/diagnostics lines for GUI (transparent decision making) ----
        try:
            lines: list[str] = []
            lines.append(f"Profil: {profile_name}  (off60={off60:+.1f}, off240={off240:+.1f})")
            # Show base -> effective thresholds
            try:
                lines.append(
                    f"Thr60 Long: {coin.baseLongThr60:.1f} → {coin.longThr60:.1f} | Thr240 Long: {coin.baseLongThr240:.1f} → {coin.longThr240:.1f}"
                )
            except Exception:
                pass

            if coin.position == "NONE":
                lines.append("Status: NONE (keine Position)")
                lines.append(f"In Date Range: {'✔' if in_date_range else '✖'}")
                if entries_blocked_kill:
                    lines.append("ENTRY BLOCKED: KILL-SWITCH (global/coin)")
                if entries_blocked_cooldown:
                    try:
                        dt_next = ts_ms_to_dt(int(last_sig_ct) + int(cooldown_ms))
                        lines.append(f"ENTRY BLOCKED: COOLDOWN bis {dt_next.strftime('%Y-%m-%d %H:%M:%S')} UTC")
                    except Exception:
                        lines.append("ENTRY BLOCKED: COOLDOWN aktiv")

                # Conditions
                r60_ok = (not np.isnan(r60_now)) and (r60_now < coin.longThr60)
                r240_ok = (not np.isnan(r240_now)) and (r240_now < coin.longThr240)
                lines.append(f"MACD CrossUp 1h: {'✔' if macdCrossUp60 else '✖'} | RSI60 {r60_now:.1f} < {coin.longThr60:.1f}: {'✔' if r60_ok else '✖'}")
                lines.append(f"MACD CrossUp 4h: {'✔' if macdCrossUp240 else '✖'} | RSI240 {r240_now:.1f} < {coin.longThr240:.1f}: {'✔' if r240_ok else '✖'}")

                allowed = longSignal
                if allowed:
                    lines.append("ERGEBNIS: ✔ LONG erlaubt (Signal)")
                else:
                    # Determine the main blocker (first failing gate)
                    if not in_date_range:
                        blocker = "Startzeit / Date-Range blockiert"
                    elif not (macdCrossUp60 or macdCrossUp240):
                        blocker = "Kein MACD CrossUp (1h/4h)"
                    elif (macdCrossUp60 and not r60_ok) or (macdCrossUp240 and not r240_ok):
                        blocker = "RSI Filter blockiert"
                    else:
                        blocker = "Kein Entry-Setup"
                    lines.append(f"ERGEBNIS: ✖ KEIN TRADE  → Blocker: {blocker}")

            elif coin.position == "LONG":
                lines.append("Status: LONG (Position offen)")
                lines.append(f"MACD CrossDown 1h: {'✔' if macdCrossDown60 else '✖'}")
                lines.append(f"MACD CrossDown 4h: {'✔' if macdCrossDown240 else '✖'}")
                if exitLong:
                    lines.append("ERGEBNIS: ✔ EXIT erlaubt (MACD)")
                else:
                    lines.append("ERGEBNIS: ✖ Halten (kein MACD Exit)")
            else:
                lines.append(f"Status: {coin.position}")

            coin.why_lines = lines
        except Exception:
            # Never fail trading loop because of diagnostics
            pass

        coin.signal_now = "NEUTRAL"
        event: Optional[str] = None

        # ---- ATR Stop-Loss/TP (optional) ----
        use_atr_sl = bool(cfg.get("use_atr_sl", False))
        atr_factor = float(cfg.get("atr_sl_factor", 1.2))

        use_atr_tp = bool(cfg.get("use_atr_tp", False))
        atr_tp_factor = float(cfg.get("atr_tp_factor", 2.0))

        atr_now = float(atr60[i1]) if (not np.isnan(atr60[i1])) else np.nan

        def _set_entry_sl_tp(pos: str, entry: float) -> tuple[float, float]:
            tp_pct = float(params.get("tp", 8.25))
            sl_pct = float(params.get("sl", 3.35))

            # SL
            if use_atr_sl and (not np.isnan(atr_now)) and atr_now > 0:
                sl = entry - (atr_now * atr_factor) if pos == "LONG" else entry + (atr_now * atr_factor)
            else:
                sl = entry * (1.0 - sl_pct / 100.0) if pos == "LONG" else entry * (1.0 + sl_pct / 100.0)

            # TP
            if use_atr_tp and (not np.isnan(atr_now)) and atr_now > 0:
                tp = entry + (atr_now * atr_tp_factor) if pos == "LONG" else entry - (atr_now * atr_tp_factor)
            else:
                tp = entry * (1.0 + tp_pct / 100.0) if pos == "LONG" else entry * (1.0 - tp_pct / 100.0)

            return float(sl), float(tp)

        # ---- SL/TP exits ----
        if coin.position == "LONG" and (not np.isnan(coin.sl_price)):
            hit_sl = confirmed_low <= coin.sl_price
            hit_tp = (not np.isnan(coin.tp_price)) and (confirmed_high >= coin.tp_price)
            if hit_sl or hit_tp:
                coin.position = "NONE"
                coin.entry_price = np.nan
                coin.sl_price = np.nan
                coin.tp_price = np.nan
                coin.signal_now = "EXIT_LONG"
                event = "EXIT_LONG"

        # SHORT positions are disabled (Binance Spot LONG-only).
        # Any legacy SHORT state is ignored.

        # ---- MACD exits / Entries (Phase 1: dedupe + deterministic timestamps) ----
        if event is None:
            if exitLong:
                cand_event = "EXIT_LONG"
                cand_id = make_signal_id(coin.ticker, cand_event, confirmed_ct)
                if cand_id != last_sig_id:
                    coin.position = "NONE"
                    coin.entry_price = np.nan
                    coin.sl_price = np.nan
                    coin.tp_price = np.nan
                    coin.signal_now = "EXIT_LONG"
                    event = cand_event
                    coin.last_signal_id = cand_id
                    coin.last_signal_candle_ms = int(confirmed_ct)

            # SHORT exits disabled (Binance Spot LONG-only).

            if event is None and longSignal:
                cand_event = "LONG"
                cand_id = make_signal_id(coin.ticker, cand_event, confirmed_ct)
                if cand_id != last_sig_id:
                    coin.position = "LONG"
                    coin.entry_price = confirmed_close
                    coin.sl_price, coin.tp_price = _set_entry_sl_tp("LONG", coin.entry_price)
                    coin.signal_now = "LONG"
                    event = cand_event
                    coin.last_signal_id = cand_id
                    coin.last_signal_candle_ms = int(confirmed_ct)

            # SHORT entries disabled (Binance Spot LONG-only).

            coin.last_event = event or "—"
            # deterministic: store the candle close time in UTC rather than wall-clock now
            coin.last_event_time = ts_ms_to_dt(confirmed_ct) if event else coin.last_event_time

        coin.df15m = df15
        coin.df1h = df1
        coin.df4h = df4
        coin.last_update = datetime.now()

        signal_id = make_signal_id(coin.ticker, event, confirmed_ct) if event else ""

        return ComputeResult(
            event=event,
            signal_id=signal_id,
            candle_close_time_ms=int(confirmed_ct),
            confirmed_close=confirmed_close,
            confirmed_high=confirmed_high,
            confirmed_low=confirmed_low,
        )

    except Exception as e:
        coin.error = f"Compute Fehler: {e}"
        coin.last_update = datetime.now()
        return None