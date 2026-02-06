# -*- coding: utf-8 -*-
from __future__ import annotations

import time
import logging
from dataclasses import dataclass
from typing import List, Optional, Any, Dict

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


@dataclass
class Kline:
    open_time: int   # ms
    open: float
    high: float
    low: float
    close: float
    volume: float
    close_time: int  # ms


class BinanceHistoryClient:
    """
    Spot klines downloader with pagination by startTime/endTime.
    Uses the same stability approach as APIManager (retries, backoff).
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

    def _get(self, path: str, params: Dict[str, Any]) -> Any:
        url = f"{self.BASE_URL}{path}"
        r = self.session.get(url, params=params, timeout=self.timeout)
        if r.status_code != 200:
            try:
                err = r.json()
            except Exception:
                err = r.text
            raise RuntimeError(f"Binance REST {r.status_code}: {err}")
        return r.json()

    def get_klines_range(
        self,
        symbol: str,
        interval: str,
        start_ms: int,
        end_ms: Optional[int] = None,
        limit: int = 1000,
        sleep_s: float = 0.05,
    ) -> List[Kline]:
        """
        Downloads klines from start_ms until end_ms (exclusive), paginating by startTime.
        """
        symbol = str(symbol).upper().strip()
        interval = str(interval).strip()
        limit = int(limit)

        out: List[Kline] = []
        cur = int(start_ms)
        end = int(end_ms) if end_ms is not None else None

        while True:
            params = {"symbol": symbol, "interval": interval, "limit": limit, "startTime": cur}
            if end is not None:
                params["endTime"] = end
            raw = self._get("/api/v3/klines", params)
            if not raw:
                break

            # Convert
            for r in raw:
                out.append(
                    Kline(
                        open_time=int(r[0]),
                        open=float(r[1]),
                        high=float(r[2]),
                        low=float(r[3]),
                        close=float(r[4]),
                        volume=float(r[5]),
                        close_time=int(r[6]),
                    )
                )

            last_open = int(raw[-1][0])
            # move to next candle
            if last_open == cur:
                break
            cur = last_open + 1

            # stop if we reached end
            if end is not None and cur >= end:
                break

            # avoid hammering the API
            if sleep_s:
                time.sleep(float(sleep_s))

            # Safety: Binance returns max 1000; if we didn't advance we stop (handled above)

        # De-duplicate by open_time (Binance can include overlap)
        dedup: Dict[int, Kline] = {}
        for k in out:
            dedup[k.open_time] = k
        ks = [dedup[t] for t in sorted(dedup)]
        logging.info("Downloaded %s %s klines: %d bars", symbol, interval, len(ks))
        return ks
