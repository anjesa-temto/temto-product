# -*- coding: utf-8 -*-
from __future__ import annotations

"""Profit forecast helpers for the GUI "Planer (5–10 Tage)".

This module intentionally does **not** promise or guarantee any profit.
It provides a *range estimate* (P10/P50/P90) based on bootstrapped historical
daily returns.

Default data source is Binance spot daily klines via the existing APIManager
(cryptovision_temto.marketdata.binance_rest.APIManager).

Notes:
  - The model is simplified by design: it treats coin returns as a basket and
    applies position sizing + costs approximately.
  - You can later replace the return stream with your own backtest equity or
    strategy trade returns for more realism.
"""

from dataclasses import dataclass
import random
from typing import Dict, List, Sequence, Tuple, Protocol


class KlinesAPI(Protocol):
    def get_klines(self, symbol: str, interval: str, limit: int = 500):
        ...


@dataclass
class ForecastResult:
    p10_profit: float
    p50_profit: float
    p90_profit: float
    p10_return: float
    p50_return: float
    p90_return: float
    exp_profit: float
    exp_return: float
    exp_max_drawdown: float
    n_sims: int
    lookback_days: int


def _to_close_prices(klines: list) -> List[float]:
    """Extract close prices from raw Binance klines."""
    closes: List[float] = []
    for k in klines or []:
        try:
            closes.append(float(k[4]))
        except Exception:
            continue
    return closes


def _prices_to_returns(prices: Sequence[float]) -> List[float]:
    rets: List[float] = []
    for i in range(1, len(prices)):
        p0 = float(prices[i - 1])
        p1 = float(prices[i])
        if p0 <= 0:
            continue
        rets.append((p1 / p0) - 1.0)
    return rets


def _quantile(xs: List[float], q: float) -> float:
    if not xs:
        return 0.0
    ys = sorted(xs)
    idx = int(round((len(ys) - 1) * q))
    idx = max(0, min(len(ys) - 1, idx))
    return float(ys[idx])


def _max_drawdown(equity_curve: Sequence[float]) -> float:
    peak = -1e18
    max_dd = 0.0
    for x in equity_curve:
        if x > peak:
            peak = x
        if peak > 0:
            dd = (peak - x) / peak
            if dd > max_dd:
                max_dd = dd
    return float(max_dd)


def _profile_scale(profile: str) -> float:
    p = (profile or "").strip().lower()
    if p in ("aggressiv", "aggressive"):
        return 1.35
    if p in ("konservativ", "conservative"):
        return 0.75
    return 1.0


def fetch_daily_returns(
    api: KlinesAPI,
    symbol: str,
    lookback_days: int = 180,
) -> List[float]:
    """Fetch daily (1d) closes and convert to daily returns."""
    lb = int(lookback_days)
    lb = max(30, min(1000, lb))
    # Need lb+1 prices to compute lb returns
    kl = api.get_klines(symbol=str(symbol).upper().strip(), interval="1d", limit=lb + 1)
    closes = _to_close_prices(kl)
    rets = _prices_to_returns(closes)
    # keep last lb returns if more
    if len(rets) > lb:
        rets = rets[-lb:]
    return rets


def forecast_profit(
    *,
    api: KlinesAPI,
    start_balance: float,
    coins: List[str],
    horizon_days: int,
    position_mode: str = "pct",  # "pct" or "fixed"
    position_value: float = 0.05,  # 5% or fixed USDT
    max_positions: int = 3,
    fee_bps: float = 7.5,
    slippage_bps: float = 5.0,
    lookback_days: int = 180,
    n_sims: int = 2000,
    profile: str = "normal",
) -> Dict[str, float]:
    """Return a dict for easy GUI binding."""

    if start_balance <= 0:
        raise ValueError("Startkapital muss > 0 sein")

    h = int(horizon_days)
    if h <= 0:
        raise ValueError("Horizont muss > 0 sein")

    if not coins:
        raise ValueError("Bitte mindestens 1 Coin auswählen")

    mp = max(1, int(max_positions))
    sims = max(200, int(n_sims))
    lb = max(30, int(lookback_days))

    # Collect returns
    coin_rets: List[List[float]] = []
    for c in coins:
        r = fetch_daily_returns(api, c, lookback_days=lb)
        if len(r) < max(20, h):
            raise ValueError(f"Zu wenig Historie für {c} (nur {len(r)} Tage)")
        coin_rets.append(r)

    risk_scale = _profile_scale(profile)
    # Simplified: distribute costs across days.
    cost_per_day = (float(fee_bps) + float(slippage_bps)) / 10000.0 / max(1, h)

    profits: List[float] = []
    returns_pct: List[float] = []
    dds: List[float] = []

    for _ in range(sims):
        equity = float(start_balance)
        curve = [equity]

        # choose up to mp coins (if more selected)
        idxs = list(range(len(coins)))
        random.shuffle(idxs)
        idxs = idxs[: min(mp, len(idxs))]
        npos = max(1, len(idxs))
        w = 1.0 / npos

        for _day in range(h):
            day_r = 0.0
            for idx in idxs:
                day_r += w * random.choice(coin_rets[idx])

            day_r = (day_r * risk_scale) - cost_per_day

            if position_mode == "fixed":
                exposure = min(equity, float(position_value) * npos)
                equity = equity + exposure * day_r
            else:
                pct = max(0.0, min(1.0, float(position_value)))
                exposure = equity * pct
                equity = equity + exposure * day_r

            curve.append(equity)
            if equity <= 0:
                equity = 0.0
                break

        prof = equity - float(start_balance)
        profits.append(prof)
        returns_pct.append((equity / float(start_balance) - 1.0) * 100.0)
        dds.append(_max_drawdown(curve))

    p10 = _quantile(profits, 0.10)
    p50 = _quantile(profits, 0.50)
    p90 = _quantile(profits, 0.90)

    r10 = _quantile(returns_pct, 0.10)
    r50 = _quantile(returns_pct, 0.50)
    r90 = _quantile(returns_pct, 0.90)

    exp_profit = sum(profits) / len(profits)
    exp_return = sum(returns_pct) / len(returns_pct)
    exp_dd = (sum(dds) / len(dds)) * 100.0

    res = ForecastResult(
        p10_profit=p10,
        p50_profit=p50,
        p90_profit=p90,
        p10_return=r10,
        p50_return=r50,
        p90_return=r90,
        exp_profit=float(exp_profit),
        exp_return=float(exp_return),
        exp_max_drawdown=float(exp_dd),
        n_sims=sims,
        lookback_days=lb,
    )

    return {
        "p10_profit": res.p10_profit,
        "p50_profit": res.p50_profit,
        "p90_profit": res.p90_profit,
        "p10_return": res.p10_return,
        "p50_return": res.p50_return,
        "p90_return": res.p90_return,
        "exp_profit": res.exp_profit,
        "exp_return": res.exp_return,
        "exp_max_drawdown": res.exp_max_drawdown,
        "n_sims": float(res.n_sims),
        "lookback_days": float(res.lookback_days),
    }
