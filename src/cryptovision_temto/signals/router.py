# -*- coding: utf-8 -*-
from __future__ import annotations

"""
Signal Router (Phase 1.2)

Goal:
  - One signal -> one log -> one push (idempotent).
  - Central place for dedupe, cooldown, kill-switch, and sending to downstream (e.g., Pionex listener).
  - Writes an audit trail (jsonl) for debugging/support.

TEMTO policy:
  - TEMTO itself does not trade on Binance.
  - Optional execution via customer-provided Pionex keys is out of scope here;
    this router only sends webhook signals to a configured Pionex Signal Listener endpoint.
"""

import json
import os
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Tuple

import requests

from cryptovision_temto.core.journal import EventJournal
from cryptovision_temto.signals.pionex import send_pionex_futures_signal


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _safe_int(x: Any, default: int = 0) -> int:
    try:
        return int(x)
    except Exception:
        return int(default)


@dataclass
class RoutedSignal:
    signal_id: str
    symbol: str
    event: str
    price: float
    pos: str
    candle_close_time_ms: int
    handled_at_utc: str

    # router decisions
    logged: bool
    pushed: bool
    sent: bool
    send_ok: bool
    send_msg: str
    skipped_reason: str


class SignalRouter:
    """
    Central router that enforces:
      - kill-switch (global + per coin)
      - cooldown (per coin)
      - dedupe (by signal_id)
      - single write to journal
      - optional downstream push (Pionex webhook)

    Persistence:
      - state file (json) stores per-symbol last_signal_id + last_signal_ms
      - audit file (jsonl) stores one line per handled signal attempt
    """

    def __init__(
        self,
        cfg: dict,
        journal: EventJournal,
        *,
        state_file: str,
        audit_file: str,
        session: Optional[requests.Session] = None,
    ):
        self.cfg = cfg or {}
        self.journal = journal
        self.state_file = str(state_file)
        self.audit_file = str(audit_file)
        self.session = session or requests.Session()

        os.makedirs(os.path.dirname(self.state_file) or ".", exist_ok=True)
        os.makedirs(os.path.dirname(self.audit_file) or ".", exist_ok=True)

        self._state: Dict[str, Dict[str, Any]] = {}
        self._load_state()

    def _load_state(self) -> None:
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, "r", encoding="utf-8") as f:
                    self._state = json.load(f) or {}
        except Exception:
            self._state = {}

    def _save_state(self) -> None:
        try:
            tmp = self.state_file + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._state, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.state_file)
        except Exception:
            pass

    def _append_audit(self, rs: RoutedSignal) -> None:
        try:
            with open(self.audit_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(asdict(rs), ensure_ascii=False) + "\n")
        except Exception:
            pass

    def _coin_override(self, symbol: str) -> dict:
        ov = (self.cfg.get("coin_overrides", {}) or {})
        return (ov.get(symbol, {}) or {})

    def _kill_switch_on(self, symbol: str) -> bool:
        if bool(self.cfg.get("kill_switch", False)):
            return True
        return bool(self._coin_override(symbol).get("kill_switch", False))

    def _cooldown_minutes(self, symbol: str) -> int:
        # coin override wins
        ov = self._coin_override(symbol)
        if "signal_cooldown_minutes" in ov:
            return _safe_int(ov.get("signal_cooldown_minutes"), 0)
        return _safe_int(self.cfg.get("signal_cooldown_minutes", 60), 60)

    def _is_entry_event(self, event: str) -> bool:
        return str(event).upper() in ("LONG", "SHORT")

    def _is_exit_event(self, event: str) -> bool:
        return str(event).upper() in ("EXIT_LONG", "EXIT_SHORT")

    def _deduped(self, symbol: str, signal_id: str) -> bool:
        st = self._state.get(symbol, {}) or {}
        return str(st.get("last_signal_id", "")) == str(signal_id)

    def _cooldown_active(self, symbol: str, now_ms: int) -> bool:
        st = self._state.get(symbol, {}) or {}
        last_ms = _safe_int(st.get("last_signal_time_ms", 0), 0)
        cd_min = self._cooldown_minutes(symbol)
        if cd_min <= 0 or last_ms <= 0:
            return False
        return (now_ms - last_ms) < (cd_min * 60_000)

    def route(
        self,
        *,
        symbol: str,
        event: str,
        price: float,
        pos: str,
        signal_id: str,
        candle_close_time_ms: int,
        candle_close_time_utc: str,
    ) -> RoutedSignal:
        """
        Routes a signal exactly once.
        Returns a RoutedSignal with decisions and outcome.
        """
        symbol = str(symbol).upper().strip()
        event = str(event).upper().strip()
        signal_id = str(signal_id).strip() or f"{symbol}:{event}:{int(candle_close_time_ms or 0)}"

        now_ms = _safe_int(candle_close_time_ms, 0) or int(datetime.now(timezone.utc).timestamp() * 1000)

        logged = False
        pushed = False
        sent = False
        send_ok = False
        send_msg = ""
        skipped_reason = ""

        # 1) Dedupe
        if self._deduped(symbol, signal_id):
            skipped_reason = "dedupe"
            rs = RoutedSignal(
                signal_id=signal_id,
                symbol=symbol,
                event=event,
                price=float(price or 0.0),
                pos=str(pos),
                candle_close_time_ms=int(now_ms),
                handled_at_utc=_utc_now(),
                logged=False,
                pushed=False,
                sent=False,
                send_ok=False,
                send_msg="",
                skipped_reason=skipped_reason,
            )
            self._append_audit(rs)
            return rs

        # 2) Kill-switch blocks NEW entries only (exits allowed)
        if self._kill_switch_on(symbol) and self._is_entry_event(event):
            skipped_reason = "kill_switch"
            # still audit it
            rs = RoutedSignal(
                signal_id=signal_id,
                symbol=symbol,
                event=event,
                price=float(price or 0.0),
                pos=str(pos),
                candle_close_time_ms=int(now_ms),
                handled_at_utc=_utc_now(),
                logged=False,
                pushed=False,
                sent=False,
                send_ok=False,
                send_msg="",
                skipped_reason=skipped_reason,
            )
            # state updated to prevent repeated spam
            self._state[symbol] = {"last_signal_id": signal_id, "last_signal_time_ms": now_ms}
            self._save_state()
            self._append_audit(rs)
            return rs

        # 3) Cooldown blocks NEW entries only (exits allowed)
        if self._cooldown_active(symbol, now_ms) and self._is_entry_event(event):
            skipped_reason = "cooldown"
            rs = RoutedSignal(
                signal_id=signal_id,
                symbol=symbol,
                event=event,
                price=float(price or 0.0),
                pos=str(pos),
                candle_close_time_ms=int(now_ms),
                handled_at_utc=_utc_now(),
                logged=False,
                pushed=False,
                sent=False,
                send_ok=False,
                send_msg="",
                skipped_reason=skipped_reason,
            )
            # state updated to prevent repeated spam
            self._state[symbol] = {"last_signal_id": signal_id, "last_signal_time_ms": now_ms}
            self._save_state()
            self._append_audit(rs)
            return rs

        # 4) Journal append (single source of truth)
        try:
            self.journal.append(
                symbol, event, float(price), str(pos),
                signal_id=signal_id,
                candle_close_time_utc=str(candle_close_time_utc or ""),
            )
            logged = True
        except Exception:
            logged = False

        # 5) Downstream push
        # Policy: push only if mode == live AND allow_live_trading true AND NOT paper_mode
        if bool(self.cfg.get("mode") == "live") and bool(self.cfg.get("allow_live_trading", False)) and (not bool(self.cfg.get("paper_mode", False))):
            sent = True
            ok, msg = send_pionex_futures_signal(self.cfg, self.session, symbol, event, float(price))
            send_ok = bool(ok)
            send_msg = str(msg or "")
        else:
            sent = False
            send_ok = False
            send_msg = "not_in_live_mode"

        # 6) Feed push decision: always push a UI message for handled signals
        pushed = True

        # 7) Persist state (so repeated runs remain idempotent)
        self._state[symbol] = {"last_signal_id": signal_id, "last_signal_time_ms": now_ms}
        self._save_state()

        rs = RoutedSignal(
            signal_id=signal_id,
            symbol=symbol,
            event=event,
            price=float(price or 0.0),
            pos=str(pos),
            candle_close_time_ms=int(now_ms),
            handled_at_utc=_utc_now(),
            logged=logged,
            pushed=pushed,
            sent=sent,
            send_ok=send_ok,
            send_msg=send_msg,
            skipped_reason=skipped_reason,
        )
        self._append_audit(rs)
        return rs


    def tail_audit(self, n: int = 50) -> List[Dict[str, Any]]:
        """Return the last N audit entries (best-effort).

        This is used by the GUI for monitoring/support. It never raises.
        """
        try:
            n = int(n or 0)
            if n <= 0:
                return []
        except Exception:
            n = 50

        path = str(self.audit_file or "")
        if not path or not os.path.exists(path):
            return []

        try:
            # Read last ~256KB to avoid huge files, then take last N lines.
            with open(path, "rb") as f:
                f.seek(0, os.SEEK_END)
                size = f.tell()
                chunk = 262144  # 256KB
                start = max(0, size - chunk)
                f.seek(start)
                data = f.read()
            text = data.decode("utf-8", errors="ignore")
            lines = [ln for ln in text.splitlines() if ln.strip()]
            tail = lines[-n:]
            out: List[Dict[str, Any]] = []
            for ln in tail:
                try:
                    out.append(json.loads(ln))
                except Exception:
                    out.append({"raw": ln})
            return out
        except Exception:
            return []
