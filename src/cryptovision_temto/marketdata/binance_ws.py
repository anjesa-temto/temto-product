# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import logging
import threading
import time
from typing import Callable, Optional

import websocket


class PriceStreamer:
    """
    Binance WebSocket streamer for multiple symbols (combined streams).

    Emits:
      - (symbol, price) via on_price callback
      - on_state callback is optional and can receive:
          * status/debug strings: on_state("connected")
          * stats tuples:        on_state(symbol, change_24h, volume_24h)

    IMPORTANT:
    Default: ping/pong disabled because many networks cause false timeouts.
    Reconnect loop handles broken connections robustly.
    """

    WS_BASE_URL = "wss://stream.binance.com:9443/stream?streams="

    def __init__(
        self,
        symbols: list[str],
        on_price: Callable[[str, float], None],
        on_state: Optional[Callable[..., None]] = None,  # NOTE: can be str or (sym, chg, vol)
        reconnect_delay: int = 5,
        max_streams_per_conn: int = 200,
        ping_interval: int = 0,   # 0 = disabled by default (recommended)
        ping_timeout: int = 10,
    ):
        self.symbols = [s.lower().strip() for s in symbols if s and str(s).strip()]
        self.symbols = self.symbols[: int(max_streams_per_conn)]

        self.on_price = on_price
        self.on_state = on_state

        self.reconnect_delay = max(1, int(reconnect_delay))
        self.max_streams_per_conn = int(max_streams_per_conn)

        self.ping_interval = max(0, int(ping_interval))
        self.ping_timeout = max(1, int(ping_timeout))

        self._ws: Optional[websocket.WebSocketApp] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()

    def _state(self, msg: str) -> None:
        if self.on_state:
            try:
                self.on_state(msg)
            except Exception:
                pass

    def _stats(self, symbol: str, change_24h: float, volume_24h: float) -> None:
        """
        Send stats via on_state as a tuple-like call:
          on_state(symbol, change_24h, volume_24h)
        """
        if self.on_state:
            try:
                self.on_state(symbol, change_24h, volume_24h)
            except Exception:
                pass

    def _build_url(self) -> str:
        # ✅ miniTicker provides 24h open/close + volumes (we need for 24h% and Vol 24h)
        streams = "/".join(f"{s}@miniTicker" for s in self.symbols)
        return f"{self.WS_BASE_URL}{streams}"

    def _on_message(self, ws, message: str) -> None:
        try:
            data = json.loads(message)
            payload = data.get("data") or {}

            # miniTicker payload fields (Binance):
            # s: symbol, c: close (last), o: open, q: quote volume (24h), v: base volume
            symbol = payload.get("s")
            close_p = payload.get("c")
            open_p = payload.get("o")
            quote_vol = payload.get("q")
            base_vol = payload.get("v")

            if symbol is None or close_p is None:
                return

            sym_u = str(symbol).upper()

            # Price
            price = float(close_p)
            self.on_price(sym_u, price)

            # 24h % change based on open -> close
            chg = 0.0
            if open_p is not None:
                op = float(open_p)
                if op > 0:
                    chg = (price - op) / op * 100.0

            # 24h volume: prefer quote volume (e.g., USDT), fallback to base volume
            vol = 0.0
            if quote_vol is not None:
                try:
                    vol = float(quote_vol)
                except Exception:
                    vol = 0.0
            if vol <= 0.0 and base_vol is not None:
                try:
                    vol = float(base_vol)
                except Exception:
                    pass

            # Push stats to UI (your GUI routes this to _on_ws_stats)
            self._stats(sym_u, chg, vol)

        except Exception as e:
            logging.warning("WS parse error: %s", e)

    def _on_error(self, ws, error) -> None:
        self._state(f"error: {error}")
        logging.warning("WS error: %s", error)
        try:
            ws.close()
        except Exception:
            pass

    def _on_close(self, ws, code, msg) -> None:
        self._state(f"closed: {code} {msg}")
        logging.warning("WS closed: code=%s reason=%s", code, msg)

    def _on_open(self, ws) -> None:
        self._state("connected")
        logging.info("WS connected")

    def _run(self) -> None:
        delay = float(self.reconnect_delay)

        while not self._stop_event.is_set():
            if not self.symbols:
                self._state("no symbols - streamer stopped")
                logging.error("PriceStreamer: symbol list is empty.")
                return

            url = self._build_url()
            self._state("connecting...")

            try:
                with self._lock:
                    self._ws = websocket.WebSocketApp(
                        url,
                        on_open=self._on_open,
                        on_message=self._on_message,
                        on_error=self._on_error,
                        on_close=self._on_close,
                    )

                # ping/pong: only if user explicitly enabled it (>0)
                ping_interval = self.ping_interval if self.ping_interval > 0 else 0

                self._ws.run_forever(
                    ping_interval=ping_interval,                 # 0 disables ping
                    ping_timeout=self.ping_timeout if ping_interval else None,
                )

            except Exception as e:
                self._state(f"run error: {e}")
                logging.warning("WS run error: %s", e)

            if self._stop_event.is_set():
                break

            delay = min(30.0, max(float(self.reconnect_delay), delay * 1.3))
            self._state(f"reconnect in {delay:.1f}s")
            time.sleep(delay)

        self._state("stopped")

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="PriceStreamer")
        self._thread.start()

    def stop(self, join: bool = True, timeout: float = 5.0) -> None:
        self._stop_event.set()
        try:
            with self._lock:
                if self._ws:
                    self._ws.close()
        except Exception:
            pass

        if join and self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout)
