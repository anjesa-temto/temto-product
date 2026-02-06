# -*- coding: utf-8 -*-
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import csv
import logging
import time

import numpy as np

from cryptovision_temto.backtest.binance_history import BinanceHistoryClient
from cryptovision_temto.ta.indicators import TA

log = logging.getLogger(__name__)


@dataclass(slots=True)
class Trade:
    symbol: str
    side: str
    entry_time_ms: int
    exit_time_ms: int
    entry_price: float
    exit_price: float
    pnl_pct: float
    reason: str = ""


@dataclass(slots=True)
class BacktestCoinResult:
    symbol: str
    trades: List[Trade]
    n_trades: int
    win_rate_pct: float
    total_return_pct: float
    max_drawdown_pct: float


def _now_stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _pick_long_thresholds_60_240(cfg_coin: Optional[Dict[str, Any]]) -> Tuple[float, float]:
    """Pick LONG entry thresholds for 60m and 240m timeframes.

    This aligns with LIVE logic (engine/compute.py):
      - longThr60  from bLong60  (fallback baseLong60)
      - longThr240 from bLong240 (fallback baseLong240)

    We clamp to [1, 99] to avoid pathological configs.
    """
    c = cfg_coin or {}
    long_thr_60 = float(c.get("bLong60", c.get("baseLong60", 35.0)))
    long_thr_240 = float(c.get("bLong240", c.get("baseLong240", 35.0)))
    long_thr_60 = max(1.0, min(99.0, long_thr_60))
    long_thr_240 = max(1.0, min(99.0, long_thr_240))
    return long_thr_60, long_thr_240


def _pick_tp_sl(cfg_coin: Optional[Dict[str, Any]]) -> Tuple[Optional[float], Optional[float]]:
    c = cfg_coin or {}

    def _first(keys: List[str]) -> Optional[float]:
        for k in keys:
            if k in c:
                try:
                    return float(c.get(k))
                except Exception:
                    return None
        return None

    sl = _first(["sl_pct", "stop_loss_pct", "sl"])
    tp = _first(["tp_pct", "take_profit_pct", "tp"])
    if sl is not None and sl <= 0:
        sl = None
    if tp is not None and tp <= 0:
        tp = None
    return tp, sl


def _max_drawdown_from_trade_returns(pnls_pct: List[float]) -> float:
    eq = 100.0
    peak = 100.0
    maxdd = 0.0
    for p in pnls_pct:
        eq *= (1.0 + p / 100.0)
        peak = max(peak, eq)
        dd = (peak - eq) / peak * 100.0 if peak else 0.0
        maxdd = max(maxdd, dd)
    return float(maxdd)


def _write_trades_csv(path: Path, trades: List[Trade]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["side","entry_time_ms","exit_time_ms","entry_price","exit_price","pnl_pct","reason"])
        for t in trades:
            w.writerow([t.side, t.entry_time_ms, t.exit_time_ms,
                        f"{t.entry_price:.10f}", f"{t.exit_price:.10f}", f"{t.pnl_pct:.6f}", t.reason])


def _write_summary_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = ["coin","n_trades","win_rate_pct","total_return_pct","max_drawdown_pct"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})


def backtest_coin(
    client: Any,
    symbol: str,
    *,
    days: Optional[int] = None,
    cfg_coin: Optional[Dict[str, Any]] = None,
    rsi_len: int = 14,
    interval_signal: str = "15m",
    interval_filter: str = "1h",
    interval_filter_240: str = "4h",
    start_ms: Optional[int] = None,
    end_ms: Optional[int] = None,
    leverage: float = 1.0,
    allow_shorts: bool = False,
    fee_rate: float = 0.0004,
    macd_fast: int = 12,
    macd_slow: int = 26,
    macd_signal: int = 9,
    **kwargs: Any,
) -> BacktestCoinResult:
    # keep signature compat
    _ = (client, interval_signal, allow_shorts, kwargs)

    long_thr_60, long_thr_240 = _pick_long_thresholds_60_240(cfg_coin)
    tp_pct, sl_pct = _pick_tp_sl(cfg_coin)

    end_ms = int(end_ms) if end_ms is not None else int(time.time() * 1000)
    if start_ms is None:
        if days is None:
            days = 180
        start_ms = end_ms - int(days) * 86_400_000
    start_ms = int(start_ms)

    hist = BinanceHistoryClient()

    # Base timeframe: 1h (60m). Secondary timeframe: 4h (240m).
    kl60 = hist.get_klines_range(symbol=str(symbol), interval=str(interval_filter), start_ms=start_ms, end_ms=end_ms)
    kl240 = hist.get_klines_range(symbol=str(symbol), interval=str(interval_filter_240), start_ms=start_ms, end_ms=end_ms)

    if (not kl60) or (len(kl60) < (int(rsi_len) + 5)):
        return BacktestCoinResult(symbol=str(symbol), trades=[], n_trades=0, win_rate_pct=0.0, total_return_pct=0.0, max_drawdown_pct=0.0)
    if (not kl240) or (len(kl240) < (int(rsi_len) + 5)):
        return BacktestCoinResult(symbol=str(symbol), trades=[], n_trades=0, win_rate_pct=0.0, total_return_pct=0.0, max_drawdown_pct=0.0)

    close60 = np.array([k.close for k in kl60], dtype="float64")
    high60 = np.array([k.high for k in kl60], dtype="float64")
    low60 = np.array([k.low for k in kl60], dtype="float64")
    ts60 = np.array([k.close_time for k in kl60], dtype="int64")

    close240 = np.array([k.close for k in kl240], dtype="float64")
    ts240 = np.array([k.close_time for k in kl240], dtype="int64")

    rsi60 = TA.rsi_wilder(close60, int(rsi_len))
    rsi240 = TA.rsi_wilder(close240, int(rsi_len))

    macd60, sig60, _ = TA.macd(close60, int(macd_fast), int(macd_slow), int(macd_signal))
    macd240, sig240, _ = TA.macd(close240, int(macd_fast), int(macd_slow), int(macd_signal))

    in_pos = False
    entry_price = 0.0
    entry_time = 0

    trades: List[Trade] = []

    # 4h pointer j tracks the most recent 4h candle with ts240[j] <= ts60[i]
    j = -1

    for i in range(1, len(kl60)):
        # advance 4h index to last closed 4h candle at or before current 1h candle close
        while (j + 1) < len(ts240) and int(ts240[j + 1]) <= int(ts60[i]):
            j += 1

        # need stable RSI/MACD values
        if np.isnan(rsi60[i]):
            continue
        if j < 1 or np.isnan(rsi240[j]):
            continue

        px_c = float(close60[i])
        px_h = float(high60[i])
        px_l = float(low60[i])
        t_ms = int(ts60[i])

        # Entry: LIVE-equivalent gate
        if not in_pos:
            cross_up_60 = TA.cross_up(float(macd60[i - 1]), float(macd60[i]), float(sig60[i - 1]), float(sig60[i]))
            cross_up_240 = TA.cross_up(float(macd240[j - 1]), float(macd240[j]), float(sig240[j - 1]), float(sig240[j]))

            allow_long = (
                (cross_up_60 and (float(rsi60[i]) < float(long_thr_60)))
                or (cross_up_240 and (float(rsi240[j]) < float(long_thr_240)))
            )

            if allow_long:
                in_pos = True
                entry_price = px_c
                entry_time = t_ms
            continue

        exit_reason = ""
        exit_price: Optional[float] = None

        if sl_pct is not None:
            sl_level = entry_price * (1.0 - sl_pct/100.0)
            if px_l <= sl_level:
                exit_price = sl_level
                exit_reason = f"SL({sl_pct:.2f}%)"

        if exit_price is None and tp_pct is not None:
            tp_level = entry_price * (1.0 + tp_pct/100.0)
            if px_h >= tp_level:
                exit_price = tp_level
                exit_reason = f"TP({tp_pct:.2f}%)"

        # Exit: LIVE-equivalent MACD cross down on either 1h or 4h
        if exit_price is None:
            cross_dn_60 = TA.cross_down(float(macd60[i - 1]), float(macd60[i]), float(sig60[i - 1]), float(sig60[i]))
            cross_dn_240 = TA.cross_down(float(macd240[j - 1]), float(macd240[j]), float(sig240[j - 1]), float(sig240[j]))

            if cross_dn_60 or cross_dn_240:
                exit_price = px_c
                if cross_dn_60 and cross_dn_240:
                    exit_reason = "MACD_EXIT_60_240"
                elif cross_dn_60:
                    exit_reason = "MACD_EXIT_60"
                else:
                    exit_reason = "MACD_EXIT_240"

        if exit_price is None:
            continue

        gross = (float(exit_price) - entry_price) / entry_price
        gross *= float(leverage or 1.0)
        fee = 2.0 * float(fee_rate or 0.0)
        net = gross - fee
        pnl_pct = net * 100.0

        trades.append(Trade(
            symbol=str(symbol),
            side="LONG",
            entry_time_ms=int(entry_time),
            exit_time_ms=int(t_ms),
            entry_price=float(entry_price),
            exit_price=float(exit_price),
            pnl_pct=float(pnl_pct),
            reason=exit_reason,
        ))

        in_pos = False
        entry_price = 0.0
        entry_time = 0

    pnls = [t.pnl_pct for t in trades]
    n = len(trades)
    win_rate = (sum(1 for p in pnls if p > 0) / n * 100.0) if n else 0.0
    total_return = float(sum(pnls)) if n else 0.0
    maxdd = _max_drawdown_from_trade_returns(pnls) if n else 0.0

    return BacktestCoinResult(
        symbol=str(symbol),
        trades=trades,
        n_trades=n,
        win_rate_pct=float(win_rate),
        total_return_pct=float(total_return),
        max_drawdown_pct=float(maxdd),
    )


def run_backtest(
    cfg: Dict[str, Any],
    *,
    days: int = 30,
    coins: Optional[Sequence[str]] = None,
    out_dir: str = "backtest_results",
    allow_shorts: bool = False,
    leverage: float = 1.0,
    rsi_len: Optional[int] = None,
    interval_filter: str = "1h",
    interval_filter_240: str = "4h",
) -> str:
    _ = allow_shorts  # spot parity
    out_root = Path(out_dir).expanduser()
    out_root.mkdir(parents=True, exist_ok=True)
    run_dir = out_root / f"backtest_{_now_stamp()}"
    run_dir.mkdir(parents=True, exist_ok=True)

    ov = (cfg.get("coin_overrides", {}) or {})
    if coins is None:
        coins_list = sorted([str(k).upper() for k in ov.keys()])
    else:
        coins_list = [str(c).strip().upper() for c in coins if str(c).strip()]

    if not coins_list:
        raise RuntimeError("No coins selected for backtest.")

    rsi_len_eff = int(rsi_len if rsi_len is not None else cfg.get("rsi_len", 14))
    macd_fast = int(cfg.get("macd_fast", 12))
    macd_slow = int(cfg.get("macd_slow", 26))
    macd_signal = int(cfg.get("macd_signal", 9))
    end_ms = int(time.time() * 1000)
    start_ms = end_ms - int(days) * 86_400_000

    summary_rows: List[Dict[str, Any]] = []
    client = None

    # Aggression profile offsets (optional). Used to shift RSI entry thresholds
    # to match LIVE behavior when users select Aggressiv/Normal/Konservativ/OPTIMIZED 2026.
    profile_name = str(cfg.get("aggression_profile", "Normal"))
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

    for sym in coins_list:
        cfg_coin = (ov.get(sym, {}) or {})
        # Per-coin profile override (optional)
        pname = str(cfg_coin.get("profile") or profile_name)
        prof_local = (profiles.get(pname, {}) or {})
        try:
            off60_local = float(prof_local.get("rsi_offset60", off60))
        except Exception:
            off60_local = off60
        try:
            off240_local = float(prof_local.get("rsi_offset240", off240))
        except Exception:
            off240_local = off240

        off60_eff = off60_local
        off240_eff = off240_local
        off60 = off60_eff
        off240 = off240_eff

        # Apply profile offsets to thresholds for this backtest run.
        # We apply offsets on top of per-coin overrides (bLong60/bLong240)
        # or baselines (baseLong60/baseLong240).
        if (off60 != 0.0) or (off240 != 0.0):
            c2 = dict(cfg_coin)
            try:
                b60 = float(c2.get("bLong60", c2.get("baseLong60", 35.0)))
            except Exception:
                b60 = 35.0
            try:
                b240 = float(c2.get("bLong240", c2.get("baseLong240", 35.0)))
            except Exception:
                b240 = 35.0
            c2["bLong60"] = max(1.0, min(99.0, b60 + off60))
            c2["bLong240"] = max(1.0, min(99.0, b240 + off240))
            cfg_coin = c2
        res = backtest_coin(
            client,
            sym,
            days=None,
            cfg_coin=cfg_coin,
            rsi_len=rsi_len_eff,
            interval_filter=interval_filter,
            interval_filter_240=interval_filter_240,
            start_ms=start_ms,
            end_ms=end_ms,
            leverage=float(leverage or 1.0),
            macd_fast=macd_fast,
            macd_slow=macd_slow,
            macd_signal=macd_signal,
        )
        _write_trades_csv(run_dir / f"trades_{sym}.csv", res.trades)
        summary_rows.append(dict(
            coin=sym,
            n_trades=int(res.n_trades),
            win_rate_pct=float(res.win_rate_pct),
            total_return_pct=float(res.total_return_pct),
            max_drawdown_pct=float(res.max_drawdown_pct),
        ))
        log.info("Backtest %s: trades=%s return=%s%%", sym, res.n_trades, res.total_return_pct)

    _write_summary_csv(run_dir / "summary.csv", summary_rows)
    return str(run_dir)