# -*- coding: utf-8 -*-
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Tuple

import requests


def _event_to_action(event: str) -> str:
    """
    Map TEMTO events to Pionex listener actions.
    LONG      -> buy
    SHORT     -> sell
    EXIT_LONG -> sell
    EXIT_SHORT-> buy
    """
    if event == "LONG":
        return "buy"
    if event == "SHORT":
        return "sell"
    if event == "EXIT_LONG":
        return "sell"
    if event == "EXIT_SHORT":
        return "buy"
    return ""


def build_pionex_payload(symbol: str, event: str, price: float, signal_type: str) -> dict:
    return {
        "data": {
            "action": _event_to_action(event),
            "contracts": "1",
            "position_size": "0",
        },
        "price": str(price if price else 0),
        "signal_param": "{}",
        "signal_type": str(signal_type),
        "symbol": str(symbol),
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


@dataclass
class PionexBotConfig:
    enabled: bool
    url: str
    signal_type: str


def get_bot_cfg(cfg: dict, symbol: str) -> PionexBotConfig:
    bots = (cfg.get("pionex_futures_bots", {}) or {})
    b = (bots.get(symbol, {}) or {})
    return PionexBotConfig(
        enabled=bool(b.get("enabled", False)),
        url=str(b.get("url", "")).strip(),
        signal_type=str(b.get("signal_type", "")).strip(),
    )


def send_pionex_futures_signal(
    cfg: dict,
    session: requests.Session,
    symbol: str,
    event: str,
    price: float,
) -> Tuple[bool, str]:
    """
    Sends signal to Pionex Futures Signal Listener webhook.
    Returns (ok, message).
    """
    # SAFETY: block any real trading in paper mode or unless explicitly enabled.
    if bool((cfg or {}).get("paper_mode", False)):
        return False, "Paper mode: blocked"
    if not bool((cfg or {}).get("allow_live_trading", False)):
        return False, "Live trading disabled (allow_live_trading=false)"

    bot = get_bot_cfg(cfg, symbol)

    if not bot.enabled:
        return False, f"Bot disabled for {symbol}"

    if not bot.url or not bot.signal_type:
        return False, f"Missing url/signal_type for {symbol}"

    payload = build_pionex_payload(symbol, event, price, bot.signal_type)

    try:
        r = session.post(bot.url, json=payload, timeout=12)
        if 200 <= r.status_code < 300:
            return True, f"HTTP {r.status_code}"
        return False, f"HTTP {r.status_code} {r.text[:180]}"
    except Exception as e:
        return False, str(e)[:180]
