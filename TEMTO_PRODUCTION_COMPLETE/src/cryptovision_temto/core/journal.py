# -*- coding: utf-8 -*-
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import os
from typing import List

import pandas as pd


@dataclass
class EventRow:
    time: str
    ticker: str
    event: str
    price: float
    pos: str
    signal_id: str = ""
    candle_close_time_utc: str = ""


class EventJournal:
    """
    CSV append journal + export helper.

    Backward compatible:
      - If an existing journal file has the legacy header (time,ticker,event,price,pos),
        we keep writing legacy rows.
      - If the file is new, we write the v2 header with signal_id + candle_close_time_utc.
    """

    LEGACY_HEADER = "time,ticker,event,price,pos"
    V2_HEADER = "time,ticker,event,price,pos,signal_id,candle_close_time_utc"

    def __init__(self, path: str = "events_journal.csv"):
        self.path = path
        self._header_cols: list[str] = []
        self._ensure_header()

    def _ensure_header(self) -> None:
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    first = f.readline().strip()
                if first:
                    self._header_cols = [c.strip() for c in first.split(",") if c.strip()]
            except Exception:
                pass
            return

        try:
            with open(self.path, "w", encoding="utf-8") as f:
                f.write(self.V2_HEADER + "\n")
            self._header_cols = self.V2_HEADER.split(",")
        except Exception:
            pass

    def append(
        self,
        ticker: str,
        event: str,
        price: float,
        pos: str,
        signal_id: str = "",
        candle_close_time_utc: str = "",
    ) -> EventRow:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        row = EventRow(
            time=ts,
            ticker=str(ticker),
            event=str(event),
            price=float(price),
            pos=str(pos),
            signal_id=str(signal_id or ""),
            candle_close_time_utc=str(candle_close_time_utc or ""),
        )

        try:
            with open(self.path, "a", encoding="utf-8") as f:
                # Legacy file? keep legacy rows
                if self._header_cols and ("signal_id" not in self._header_cols):
                    f.write(f"{row.time},{row.ticker},{row.event},{row.price},{row.pos}\n")
                else:
                    f.write(
                        f"{row.time},{row.ticker},{row.event},{row.price},{row.pos},{row.signal_id},{row.candle_close_time_utc}\n"
                    )
        except Exception:
            pass

        return row

    def export(self, rows: List[EventRow], out_path: str) -> None:
        df = pd.DataFrame([asdict(r) for r in rows])
        df.to_csv(out_path, index=False, encoding="utf-8")
