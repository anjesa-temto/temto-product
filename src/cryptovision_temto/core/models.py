# -*- coding: utf-8 -*-
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

import numpy as np
import pandas as pd


@dataclass
class IndicatorRow:
    ts: int
    open: float
    high: float
    low: float
    close: float

    rsi60: float
    rsi240: float

    macd60: float
    macdSig60: float
    macdHist60: float

    macd240: float
    macdSig240: float
    macdHist240: float

    atr60: float
    atrSma60: float
    volRatio60: float
    longThr60: float
    shortThr60: float

    atr240: float
    atrSma240: float
    volRatio240: float
    longThr240: float
    shortThr240: float

    signal_now: str
    position: str


class CoinData:
    """
    Runtime state for one coin.
    """

    def __init__(self, ticker: str, name: str):
        self.ticker = str(ticker)
        self.name = str(name)

        # live price snapshot (REST/WS)
        self.price: float = 0.0
        self.change_24h: float = 0.0
        self.volume_24h: float = 0.0

        # indicators (last confirmed candle)
        self.rsi60: float = np.nan
        self.rsi240: float = np.nan

        self.macd60: float = np.nan
        self.macdSig60: float = np.nan
        self.macdHist60: float = np.nan

        self.macd240: float = np.nan
        self.macdSig240: float = np.nan
        self.macdHist240: float = np.nan

        self.longThr60: float = np.nan
        self.shortThr60: float = np.nan
        self.longThr240: float = np.nan
        self.shortThr240: float = np.nan

        # --- Debug/UX: show effective thresholds (base -> profile-adjusted) ---
        # Filled by engine.compute; used by GUI to display what changed by profile.
        self.baseLongThr60: float = np.nan
        self.baseShortThr60: float = np.nan
        self.baseLongThr240: float = np.nan
        self.baseShortThr240: float = np.nan
        self.profile_name: str = "Normal"
        self.profile_off60: float = 0.0
        self.profile_off240: float = 0.0

        # Precomputed WHY/diagnostics lines for the selected coin (GUI).
        self.why_lines: list[str] = []

        # position state
        self.position: str = "NONE"  # NONE/LONG (SHORT disabled for Spot)
        self.entry_price: float = np.nan
        self.sl_price: float = np.nan
        self.tp_price: float = np.nan

        # signals/events
        self.signal_now: str = "NEUTRAL"
        self.last_event: str = "—"
        self.last_event_time: Optional[datetime] = None

        # Phase 1: signal auditing + cooldown
        self.last_signal_id: str = ""
        self.last_signal_candle_ms: Optional[int] = None

        # alerts
        self.last_alert_time: Optional[datetime] = None
        self.last_alert_event: str = "—"

        # raw data for charting / debugging
        self.df15m: Optional[pd.DataFrame] = None
        self.df1h: Optional[pd.DataFrame] = None
        self.df4h: Optional[pd.DataFrame] = None
        self.indicator_rows: List[IndicatorRow] = []

        # last error
        self.error: Optional[str] = None

        self.last_update: datetime = datetime.now()
