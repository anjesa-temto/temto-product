from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Tuple
import numpy as np

from cryptovision_temto.backtest.runner import backtest_coin, Trade
from cryptovision_temto.backtest.binance_history import BinanceHistoryClient

MS_DAY = 24*60*60*1000

@dataclass(frozen=True)
class WFConfig:
    select_days: int = 90
    oos_days: int = 30
    step_days: int = 30
    min_windows: int = 4

@dataclass(frozen=True)
class Gates:
    min_trades: int = 20
    min_profit_factor: float = 1.15
    min_ev_per_trade: float = 0.0
    max_drawdown_pct: float = 12.0

def _max_drawdown_from_returns(trade_pnls: List[float]) -> float:
    # Equity curve from sequential trades (simplified). You can replace with candle-level equity if available.
    eq = 1.0
    peak = 1.0
    max_dd = 0.0
    for p in trade_pnls:
        eq *= (1.0 + p/100.0)
        if eq > peak:
            peak = eq
        dd = (peak - eq)/peak if peak>0 else 0.0
        max_dd = max(max_dd, dd)
    return max_dd*100.0

def compute_metrics(trades: List[Trade]) -> Dict[str, Any]:
    n = len(trades)
    if n == 0:
        return dict(trades=0, net_return_pct=0.0, max_drawdown_pct=0.0, profit_factor=0.0,
                    ev_per_trade=0.0, win_rate=0.0, avg_win=0.0, avg_loss=0.0)
    pnls = np.array([t.pnl_pct for t in trades], dtype=float)
    net = float(np.prod(1.0 + pnls/100.0) - 1.0) * 100.0
    wins = pnls[pnls>0]
    losses = pnls[pnls<0]
    avg_win = float(wins.mean()) if len(wins) else 0.0
    avg_loss = float(losses.mean()) if len(losses) else 0.0
    pf = float(wins.sum() / (-losses.sum())) if len(losses) and wins.sum()>0 else (float('inf') if wins.sum()>0 else 0.0)
    ev = float(pnls.mean())
    win_rate = float((pnls>0).mean())
    max_dd = float(_max_drawdown_from_returns(list(pnls)))
    return dict(
        trades=n,
        net_return_pct=net,
        max_drawdown_pct=max_dd,
        profit_factor=pf if np.isfinite(pf) else 3.0,
        ev_per_trade=ev,
        win_rate=win_rate,
        avg_win=avg_win,
        avg_loss=avg_loss
    )

def pass_gates(m: Dict[str, Any], g: Gates) -> int:
    return int(
        m["trades"] >= g.min_trades and
        m["profit_factor"] >= g.min_profit_factor and
        m["ev_per_trade"] > g.min_ev_per_trade and
        m["max_drawdown_pct"] <= g.max_drawdown_pct
    )

def score(m: Dict[str, Any]) -> float:
    calmar = (m["net_return_pct"] / m["max_drawdown_pct"]) if m["max_drawdown_pct"]>0 else 5.0
    calmar = max(min(calmar, 5.0), -5.0)
    pf = max(min(m["profit_factor"], 3.0), 0.0)
    ev = max(min(m["ev_per_trade"], 5.0), -5.0)

    calmar_norm = (calmar + 5.0)/10.0
    pf_norm = pf/3.0
    ev_norm = (ev + 5.0)/10.0
    trade_bonus = np.log1p(m["trades"])
    trade_bonus_norm = min(trade_bonus/5.0, 1.0)
    return 0.45*calmar_norm + 0.35*pf_norm + 0.15*ev_norm + 0.05*trade_bonus_norm

def iter_windows(start_ms: int, end_ms: int, cfg: WFConfig) -> List[Tuple[int,int,int,int]]:
    out=[]
    s=start_ms
    while True:
        select_start=s
        select_end=s + cfg.select_days*MS_DAY
        oos_start=select_end
        oos_end=oos_start + cfg.oos_days*MS_DAY
        if oos_end> end_ms:
            break
        out.append((select_start,select_end,oos_start,oos_end))
        s += cfg.step_days*MS_DAY
    return out

def write_schema(conn: sqlite3.Connection, schema_sql: str) -> None:
    conn.executescript(schema_sql)

def run_walkforward(
    db_path: str,
    schema_sql_path: str,
    strategy_id: str,
    schema_version: str,
    symbols: List[str],
    cfg_coin_params: Dict[str, Dict[str, float]],
    *,
    start_ms: int,
    end_ms: int,
    wf_cfg: WFConfig = WFConfig(),
    gates: Gates = Gates(),
    days_for_oos: Optional[int] = None,
    rsi_len: int = 11
) -> str:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    schema_sql = open(schema_sql_path,"r",encoding="utf-8").read()
    write_schema(conn, schema_sql)

    run_id = str(uuid.uuid4())
    conn.execute("INSERT INTO wf_run(run_id,strategy_id,schema_version,created_at,notes) VALUES(?,?,?,?,?)",
                 (run_id, strategy_id, schema_version, str(int(end_ms)), "walk-forward"))

    client = BinanceHistoryClient()
    windows = iter_windows(start_ms, end_ms, wf_cfg)

    for sym in symbols:
        coin_cfg = cfg_coin_params.get(sym, {})
        for (sel_s, sel_e, oos_s, oos_e) in windows:
            window_id = str(uuid.uuid4())
            conn.execute(
                "INSERT INTO wf_window(window_id,run_id,symbol,select_start_ms,select_end_ms,oos_start_ms,oos_end_ms) VALUES(?,?,?,?,?,?,?)",
                (window_id, run_id, sym, sel_s, sel_e, oos_s, oos_e)
            )
            # Backtest only OOS window length; we pass explicit start/end. days parameter is used to define sim_start within warmup;
            # set days to oos_days to keep semantics.
            days = days_for_oos if days_for_oos is not None else wf_cfg.oos_days
            res = backtest_coin(client, sym, days=days, cfg_coin=coin_cfg, rsi_len=rsi_len,
                                interval_signal="15m", interval_filter="1h",
                                start_ms=sel_s, end_ms=oos_e)
            m = compute_metrics(res.trades)
            p = pass_gates(m, gates)
            s = score(m)
            if p == 0:
                s *= 0.25

            conn.execute(
                "INSERT INTO wf_metrics(window_id,trades,net_return_pct,max_drawdown_pct,profit_factor,ev_per_trade,win_rate,avg_win,avg_loss,pass_gates,score) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (window_id, m["trades"], m["net_return_pct"], m["max_drawdown_pct"], m["profit_factor"], m["ev_per_trade"],
                 m["win_rate"], m["avg_win"], m["avg_loss"], p, s)
            )
            # store trades
            for t in res.trades:
                conn.execute(
                    "INSERT INTO wf_trade(trade_id,window_id,symbol,side,entry_time_ms,exit_time_ms,entry_price,exit_price,pnl_pct,reason) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (str(uuid.uuid4()), window_id, sym, t.side, t.entry_time, t.exit_time, t.entry_price, t.exit_price, t.pnl_pct, t.reason)
                )

    conn.commit()
    conn.close()
    return run_id
