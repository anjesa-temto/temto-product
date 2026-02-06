# -*- coding: utf-8 -*-
from __future__ import annotations

import logging
from typing import Any, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class APIManager:
    """
    Minimal, stable Binance REST wrapper used by compute.py / GUI.

    Methods expected by your code:
      - get_klines(symbol, interval, limit=500) -> list
    """

    BASE_URL = "https://api.binance.com"

    def __init__(self, timeout: float = 10.0, retries: int = 3, backoff: float = 0.5):
        self.timeout = float(timeout)

        self.session = requests.Session()
        retry = Retry(
            total=int(retries),
            connect=int(retries),
            read=int(retries),
            status=int(retries),
            backoff_factor=float(backoff),
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    def _get(self, path: str, params: Optional[dict[str, Any]] = None) -> Any:
        url = f"{self.BASE_URL}{path}"
        r = self.session.get(url, params=params or {}, timeout=self.timeout)
        if r.status_code != 200:
            # Binance returns JSON error details; log them
            try:
                err = r.json()
            except Exception:
                err = r.text
            raise RuntimeError(f"Binance REST {r.status_code}: {err}")
        return r.json()

    def get_klines(self, symbol: str, interval: str, limit: int = 500):
        """
        Returns raw Binance klines (list of lists):
        [
          [
            0 open time,
            1 open,
            2 high,
            3 low,
            4 close,
            5 volume,
            6 close time,
            7 quote asset volume,
            ...
          ],
          ...
        ]
        """
        try:
            symbol = str(symbol).upper().strip()
            interval = str(interval).strip()
            limit = int(limit)
            return self._get("/api/v3/klines", {"symbol": symbol, "interval": interval, "limit": limit})
        except Exception as e:
            logging.warning("APIManager.get_klines error: %s", e)
            return []


    def get_ticker_24h(self, symbol: str) -> dict[str, Any]:
        """Returns Binance 24h ticker stats for a symbol (REST fallback / initial snapshot)."""
        try:
            symbol = str(symbol).upper().strip()
            return self._get("/api/v3/ticker/24hr", {"symbol": symbol})
        except Exception as e:
            logging.warning("APIManager.get_ticker_24h error: %s", e)
            return {}
