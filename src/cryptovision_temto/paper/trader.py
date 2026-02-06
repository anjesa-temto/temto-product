# -*- coding: utf-8 -*-
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Any
from datetime import datetime, timezone


@dataclass
class Position:
    symbol: str
    side: str          # "LONG" or "SHORT"
    qty: float
    entry_price: float
    leverage: float
    entry_time: datetime

    def unrealized_pnl(self, price: float) -> float:
        if self.qty <= 0 or price <= 0:
            return 0.0
        if self.side == "LONG":
            return (price - self.entry_price) * self.qty * self.leverage
        if self.side == "SHORT":
            return (self.entry_price - price) * self.qty * self.leverage
        return 0.0


class PaperTrader:
    """
    Very small, deterministic paper-trading engine.

    Goals:
      - Never sends real orders.
      - Uses signals/events (LONG/SHORT/EXIT_LONG/EXIT_SHORT) to open/close positions.
      - Tracks cash, equity, realized/unrealized PnL.
      - Provides an equity curve for GUI plotting.

    Sizing model:
      - Uses cfg.paper_trade_usdt per new position (notional in quote currency, e.g. USDT).
      - qty = paper_trade_usdt / price
      - leverage multiplies PnL (simple model; fees optional).
    """

    def __init__(self, cfg: dict):
        self.cfg = cfg or {}
        self.enabled: bool = bool(self.cfg.get("paper_mode", True))

        self.start_balance: float = float(self.cfg.get("paper_start_balance_usdt", 1000.0))
        self.cash: float = float(self.start_balance)

        self.trade_usdt: float = float(self.cfg.get("paper_trade_usdt", 50.0))
        self.fee_rate: float = float(self.cfg.get("paper_fee_rate", 0.0004))

        self.positions: Dict[str, Position] = {}
        self.realized_pnl: float = 0.0

        # (ts, equity)
        self.equity_curve: list[tuple[datetime, float]] = []

    def set_enabled(self, on: bool) -> None:
        self.enabled = bool(on)

    def reset(self) -> None:
        self.cash = float(self.start_balance)
        self.positions.clear()
        self.realized_pnl = 0.0
        self.equity_curve.clear()

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def equity(self, prices: Dict[str, float]) -> float:
        eq = float(self.cash)
        for sym, pos in self.positions.items():
            p = float(prices.get(sym, 0.0))
            eq += pos.unrealized_pnl(p)
        return eq

    def update_curve(self, prices: Dict[str, float]) -> None:
        if not self.enabled:
            return
        eq = self.equity(prices)
        self.equity_curve.append((self._now(), eq))
        # cap memory
        if len(self.equity_curve) > 2000:
            self.equity_curve = self.equity_curve[-2000:]

    def on_event(self, symbol: str, event: str, price: float, leverage: float = 1.0) -> Optional[dict]:
        """
        Process a strategy event.

        Returns an optional dict describing the paper trade action, for GUI feed.
        """
        if not self.enabled:
            return None

        symbol = str(symbol).upper()
        event = str(event).upper().strip()
        price = float(price or 0.0)
        if price <= 0:
            return None

        lev = float(leverage or 1.0)
        if lev <= 0:
            lev = 1.0

        # normalize exits
        if event == "EXIT":
            # ambiguous: close any open position
            return self._close_any(symbol, price)

        if event in ("EXIT_LONG", "EXIT_SHORT"):
            return self._close_any(symbol, price)

        if event in ("LONG", "SHORT"):
            # if opposite position exists, close first
            existing = self.positions.get(symbol)
            if existing and existing.side != event:
                self._close_any(symbol, price)

            # open if none
            if symbol not in self.positions:
                return self._open(symbol, event, price, lev)

        return None

    def _open(self, symbol: str, side: str, price: float, leverage: float) -> dict:
        # Notional sizing
        notional = min(self.trade_usdt, max(0.0, self.cash))
        if notional <= 0:
            return {"action": "SKIP", "reason": "no_cash", "symbol": symbol}

        qty = notional / price
        fee = notional * self.fee_rate
        self.cash -= fee  # fee paid from cash

        pos = Position(
            symbol=symbol,
            side=side,
            qty=qty,
            entry_price=price,
            leverage=leverage,
            entry_time=self._now(),
        )
        self.positions[symbol] = pos
        return {"action": "OPEN", "symbol": symbol, "side": side, "qty": qty, "price": price, "fee": fee, "leverage": leverage}

    def _close_any(self, symbol: str, price: float) -> Optional[dict]:
        pos = self.positions.get(symbol)
        if not pos:
            return None

        # Realize PnL
        pnl = pos.unrealized_pnl(price)
        notional = pos.qty * price
        fee = notional * self.fee_rate

        self.realized_pnl += pnl - fee
        self.cash += pnl
        self.cash -= fee

        del self.positions[symbol]
        return {"action": "CLOSE", "symbol": symbol, "side": pos.side, "qty": pos.qty, "price": price, "pnl": pnl, "fee": fee, "leverage": pos.leverage}
