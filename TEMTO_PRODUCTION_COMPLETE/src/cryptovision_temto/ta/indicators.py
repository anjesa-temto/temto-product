# -*- coding: utf-8 -*-
from __future__ import annotations

import numpy as np
import pandas as pd


class TA:
    @staticmethod
    def ema(arr: np.ndarray, period: int) -> np.ndarray:
        s = pd.Series(arr, dtype="float64")
        return s.ewm(span=period, adjust=False).mean().to_numpy()

    @staticmethod
    def rsi_wilder(closes: np.ndarray, period: int = 14) -> np.ndarray:
        n = len(closes)
        out = np.full(n, np.nan, dtype="float64")
        if n < period + 1:
            return out

        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0.0)
        losses = np.where(deltas < 0, -deltas, 0.0)

        avg_gain = np.mean(gains[:period])
        avg_loss = np.mean(losses[:period])

        def rsi_from(av_g, av_l):
            if av_l == 0:
                return 100.0 if av_g > 0 else 50.0
            rs = av_g / av_l
            return 100.0 - (100.0 / (1.0 + rs))

        out[period] = rsi_from(avg_gain, avg_loss)
        for i in range(period + 1, n):
            g = gains[i - 1]
            l = losses[i - 1]
            avg_gain = (avg_gain * (period - 1) + g) / period
            avg_loss = (avg_loss * (period - 1) + l) / period
            out[i] = rsi_from(avg_gain, avg_loss)
        return out

    @staticmethod
    def macd(closes: np.ndarray, fast: int, slow: int, signal: int):
        ema_fast = TA.ema(closes, fast)
        ema_slow = TA.ema(closes, slow)
        macd_line = ema_fast - ema_slow
        sig_line = TA.ema(macd_line, signal)
        hist = macd_line - sig_line
        return macd_line, sig_line, hist

    @staticmethod
    def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        n = len(close)
        out = np.full(n, np.nan, dtype="float64")
        if n < 2:
            return out

        prev_close = np.roll(close, 1)
        prev_close[0] = close[0]
        tr = np.maximum(high - low, np.maximum(np.abs(high - prev_close), np.abs(low - prev_close)))

        if n < period:
            return out

        out[period - 1] = np.mean(tr[:period])
        for i in range(period, n):
            out[i] = (out[i - 1] * (period - 1) + tr[i]) / period
        return out

    @staticmethod
    def sma(arr: np.ndarray, period: int) -> np.ndarray:
        s = pd.Series(arr, dtype="float64")
        return s.rolling(window=period, min_periods=period).mean().to_numpy()

    @staticmethod
    def cross_up(a_prev, a_now, b_prev, b_now) -> bool:
        return (a_prev <= b_prev) and (a_now > b_now)

    @staticmethod
    def cross_down(a_prev, a_now, b_prev, b_now) -> bool:
        return (a_prev >= b_prev) and (a_now < b_now)
