# -*- coding: utf-8 -*-
from __future__ import annotations

import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from cryptovision_temto.ta.indicators import TA


class ChartPanel:
    """
    Matplotlib chart panel (Tkinter) for one selected coin.
    Renders: Candles + optional EMA + optional RSI + optional MACD
    """

    def __init__(self, parent, theme: dict):
        self.theme = theme

        self.fig = Figure(figsize=(10, 4), dpi=100, facecolor=theme["UI_BG"])
        self.canvas = FigureCanvasTkAgg(self.fig, master=parent)
        self.widget = self.canvas.get_tk_widget()
        self.widget.pack(fill="both", expand=True)

        # Robustere Layout-Engine für Tkinter-Embedding (statt tight_layout/subplots_adjust)
        try:
            self.fig.set_constrained_layout(True)
        except Exception:
            pass

        # --- Clickable indicator toggles (TradingView-like readout) ---
        # Toggle state is persisted in config via: chart_ma_enabled_periods
        # (list of ints). Clicking on an MA entry in the top-left readout
        # toggles visibility of that MA line.
        self._pick_map = {}  # matplotlib Artist -> (kind, payload)
        # Artists used for the top-left indicator readout (texts + bbox patches).
        # We remove them on each redraw to prevent stacking, which can break picking.
        self._readout_artists = []
        self._pending_readout_hits = []  # list of (artist_for_bbox, kind, payload)
        self._last_coin = None
        self._cfg_ref = None
        # Click-toggles disabled: use GUI checkboxes instead (more robust under DPI/Windows).
        # (We keep internal structures but do not bind mpl events.)
        self._readout_hits = []  # list of (bbox_pixels, kind, payload)

    def _on_pick(self, event):
        """Handle clicks on indicator readout items."""
        artist = getattr(event, "artist", None)
        if artist is None:
            return
        key = self._pick_map.get(artist)
        if not key:
            return

        kind, payload = key
        cfg = self._cfg_ref
        coin = self._last_coin
        if cfg is None or coin is None:
            return

        if kind == "ma":
            n = int(payload)
            enabled = cfg.get("chart_ma_enabled_periods")
            if not isinstance(enabled, list):
                enabled = list(cfg.get("chart_ma_periods", [7, 25, 99]) or [7, 25, 99])
            # Toggle
            if n in enabled:
                enabled = [p for p in enabled if int(p) != n]
            else:
                enabled = enabled + [n]
            # Keep the original order (as defined by chart_ma_periods)
            base = [int(p) for p in (cfg.get("chart_ma_periods", [7, 25, 99]) or [7, 25, 99])]
            enabled_sorted = [p for p in base if p in set(int(x) for x in enabled)]
            # Append any extra periods not in base
            for p in enabled:
                pi = int(p)
                if pi not in enabled_sorted:
                    enabled_sorted.append(pi)
            cfg["chart_ma_enabled_periods"] = enabled_sorted

            # Redraw
            try:
                self.update(coin, cfg)
            except Exception:
                pass


    def _on_click(self, event):
        """
        Reliable click handling for the top-left indicator readout.

        We maintain pixel-space hitboxes for each readout entry (computed after draw).
        If the click lands inside a hitbox, we toggle the corresponding item.
        """
        try:
            x = float(getattr(event, "x", None))
            y = float(getattr(event, "y", None))
        except Exception:
            return
        if x is None or y is None:
            return

        # Iterate newest-first (in case of overlap)
        for bbox, kind, payload in reversed(self._readout_hits or []):
            try:
                x0, y0, x1, y1 = bbox  # pixel coords
                if x0 <= x <= x1 and y0 <= y <= y1:
                    # Reuse the same toggle logic as pick handler
                    class _E: pass
                    e = _E()
                    e.artist = None
                    # Directly toggle
                    cfg = self._cfg_ref
                    coin = self._last_coin
                    if cfg is None or coin is None:
                        return
                    if kind == "ma":
                        n = int(payload)
                        enabled = cfg.get("chart_ma_enabled_periods")
                        if not isinstance(enabled, list):
                            enabled = list(cfg.get("chart_ma_periods", [7, 25, 99]) or [7, 25, 99])
                        if n in enabled:
                            enabled = [p for p in enabled if int(p) != n]
                        else:
                            enabled = enabled + [n]
                        base = [int(p) for p in (cfg.get("chart_ma_periods", [7, 25, 99]) or [7, 25, 99])]
                        enabled_sorted = [p for p in base if p in set(int(x) for x in enabled)]
                        for p in enabled:
                            pi = int(p)
                            if pi not in enabled_sorted:
                                enabled_sorted.append(pi)
                        cfg["chart_ma_enabled_periods"] = enabled_sorted
                        try:
                            self.update(coin, cfg)
                        except Exception:
                            pass
                    return
            except Exception:
                continue

    def _style_ax(self, ax):
        ax.set_facecolor(self.theme["PANEL_BG"])
        ax.grid(alpha=self.theme["GRID_ALPHA"])
        ax.tick_params(colors=self.theme["MUTED"])
        for spine in ax.spines.values():
            spine.set_color("#2b3138")

    def _fmt_price(self, v: float) -> str:
        try:
            v = float(v)
        except Exception:
            return "—"
        av = abs(v)
        if np.isnan(v):
            return "—"
        if av >= 1000:
            return f"{v:,.2f}"
        if av >= 1:
            return f"{v:,.4f}"
        return f"{v:,.6f}"

    def _draw_indicator_readout(self, ax, items):
        """TradingView-like indicator list (top-left) with current values.

        Notes:
        - MA entries (SMA/EMA periods) are clickable to toggle visibility.
        """
        if not items:
            return
        # Remove previously drawn readout artists so they don't stack up.
        for a in getattr(self, "_readout_artists", []) or []:
            try:
                a.remove()
            except Exception:
                pass
        self._readout_artists = []
        self._pending_readout_hits = []  # list of (artist_for_bbox, kind, payload)

        # Remove pick-map entries for readout artists only (keep line pick-map entries).
        try:
            from matplotlib.text import Text as _MplText
            from matplotlib.patches import Patch as _MplPatch
            for _k in list(self._pick_map.keys()):
                if isinstance(_k, (_MplText, _MplPatch)):
                    del self._pick_map[_k]
        except Exception:
            # If something goes wrong, it's safer to clear all pick-map entries.
            self._pick_map = {}
        x0 = 0.01
        y0 = 0.98
        dy = 0.055
        for i, (label, value, color, meta) in enumerate(items):
            y = y0 - i * dy
            txt = f"{label}  {value}"
            t = ax.text(
                x0,
                y,
                txt,
                transform=ax.transAxes,
                ha="left",
                va="top",
                fontsize=9,
                color=color,
                bbox=dict(
                    boxstyle="round,pad=0.25",
                    facecolor=self.theme["PANEL_BG"],
                    edgecolor="#2b3138",
                    alpha=0.65,
                ),
            )

            # Track artists for cleanup on next redraw
            self._readout_artists.append(t)

            # Make MA items clickable
            if meta and meta.get("kind") == "ma":
                try:
                    period_i = int(meta.get("period"))
                    t.set_picker(True)
                    # A little bigger pick radius helps on high DPI
                    t.set_pickradius(8)
                    self._pick_map[t] = ("ma", period_i)
                    self._pending_readout_hits.append((t, "ma", period_i))

                    # Also make the bbox patch clickable (users often click the box, not the glyphs)
                    p = t.get_bbox_patch()
                    if p is not None:
                        try:
                            p.set_picker(True)
                            # pickradius is available for some artists; ignore if not
                            try:
                                p.set_pickradius(8)
                            except Exception:
                                pass
                            self._pick_map[p] = ("ma", period_i)
                            self._pending_readout_hits.append((p, "ma", period_i))
                            self._readout_artists.append(p)
                        except Exception:
                            pass
                except Exception:
                    pass

    def update(self, coin, cfg: dict):
        """
        coin: CoinData
        cfg: config dict
        """
        if coin is None:
            return

        # keep refs for clickable toggles
        self._last_coin = coin
        self._cfg_ref = cfg

        # Choose chart timeframe (visual only)
        tf = str(cfg.get("chart_timeframe", "60m")).lower()
        if tf in ("15m", "15"):
            df_src = getattr(coin, "df15m", None)
        elif tf in ("240m", "4h", "240"):
            df_src = getattr(coin, "df4h", None)
        else:
            # default 60m / 1h
            df_src = getattr(coin, "df1h", None)

        if df_src is None or df_src.empty:
            return

        # --- Data window (use enough candles for MA warmup) ---
        window = int(cfg.get("chart_window", 240))
        try:
            df_full = df_src.tail(max(window, 400)).reset_index(drop=True)
        except Exception:
            return
        if len(df_full) < 60:
            return

        show_rsi = bool(cfg.get("chart_show_rsi", True))
        show_macd = bool(cfg.get("chart_show_macd", True))
        show_volume = bool(cfg.get("chart_show_volume", True))
        show_ema = bool(cfg.get("chart_show_ema", True))

        # Indicator parameters (for warmup / slicing)
        ov = (cfg.get("coin_overrides", {}) or {}).get(getattr(coin, "ticker", ""), {}) or {}
        rsi_len = int(ov.get("rsi_len", cfg.get("rsi_len", 14)))

        macd_fast = int(cfg.get("macd_fast", 12))
        macd_slow = int(cfg.get("macd_slow", 26))
        macd_sig = int(cfg.get("macd_signal", 9))

        ma_mode = str(cfg.get("chart_ma_mode", "SMA")).upper()
        periods = cfg.get("chart_ma_periods", [7, 25, 99])
        try:
            periods = [int(p) for p in periods]
        except Exception:
            periods = [7, 25, 99]

        warmup = 0
        if show_ema and periods:
            warmup = max(warmup, max(periods) - 1)
        if show_rsi:
            warmup = max(warmup, max(1, rsi_len))
        if show_macd:
            warmup = max(warmup, macd_slow + macd_sig)

        start = warmup if len(df_full) > warmup + 30 else 0
        df = df_full.iloc[start:].reset_index(drop=True)

        closes_full = df_full["close"].to_numpy(dtype="float64")
        closes = closes_full[start:]
        x = np.arange(len(df), dtype="int64")

        self.fig.clear()

        rows = 1 + (1 if show_volume else 0) + (1 if show_rsi else 0) + (1 if show_macd else 0)

        # Layout ratios (TradingView-like): price dominant + compact subpanels
        ratios = []
        if rows == 1:
            ratios = [1.0]
        else:
            # Base price ratio
            ratios.append(0.80 if rows == 2 else (0.70 if rows == 3 else 0.65))
            # Then add remaining panels in the order: volume, rsi, macd
            if show_volume:
                ratios.append(0.20 if rows == 2 else (0.15 if rows == 3 else 0.15))
            if show_rsi:
                ratios.append(0.20 if rows == 2 else (0.15 if rows == 3 else 0.12))
            if show_macd:
                ratios.append(0.20 if rows == 2 else (0.15 if rows == 3 else 0.08))

        gs = self.fig.add_gridspec(rows, 1, height_ratios=ratios, hspace=0.06)

        ax_price = self.fig.add_subplot(gs[0, 0])
        self._style_ax(ax_price)

        ax_vol = None
        ax_rsi = None
        ax_macd = None

        # Create sub-axes in a deterministic order
        _row = 1
        if show_volume:
            ax_vol = self.fig.add_subplot(gs[_row, 0], sharex=ax_price)
            self._style_ax(ax_vol)
            _row += 1
        if show_rsi:
            ax_rsi = self.fig.add_subplot(gs[_row, 0], sharex=ax_price)
            self._style_ax(ax_rsi)
            _row += 1

        if show_macd:
            ax_macd = self.fig.add_subplot(gs[_row, 0], sharex=ax_price)
            self._style_ax(ax_macd)
            _row += 1

        ax_price.set_title(
            f"{coin.ticker} • 1h • Pos: {coin.position} • NOW: {coin.signal_now} • LAST: {coin.last_event}",
            fontsize=11,
            color=self.theme["TEXT"],
        )

        # Candles
        width = 0.6
        for i in range(len(df)):
            o = float(df["open"].iloc[i])
            h = float(df["high"].iloc[i])
            l = float(df["low"].iloc[i])
            cl = float(df["close"].iloc[i])
            up = cl >= o
            color = self.theme["GREEN"] if up else self.theme["RED"]
            ax_price.vlines(i, l, h, color=color, linewidth=1.0, alpha=0.9)
            y = min(o, cl)
            height = abs(cl - o) if abs(cl - o) > 0 else 1e-12
            ax_price.add_patch(
                Rectangle((i - width / 2, y), width, height, facecolor=color, edgecolor=color, alpha=0.70)
            )

        
        # Volume panel (TradingView-like) - colored by candle direction
        if ax_vol is not None and "volume" in df.columns:
            vols = df["volume"].to_numpy(dtype="float64")
            for i in range(len(df)):
                o = float(df["open"].iloc[i])
                cl = float(df["close"].iloc[i])
                up = cl >= o
                color = self.theme["GREEN"] if up else self.theme["RED"]
                ax_vol.bar(i, vols[i], width=0.8, color=color, alpha=0.45)

            ax_vol.set_title("Volume", fontsize=10, color=self.theme["TEXT"])
            # keep TV-style minimal y-axis; hide labels
            ax_vol.tick_params(labelleft=False)

        indicator_items = []

        # EMA / MA overlays (TradingView-style readout)

        if show_ema:
            def _ma(arr, n):
                return TA.ema(arr, n) if ma_mode == "EMA" else TA.sma(arr, n)

            # Assign colors (first = yellow, second = purple, third = red, then cycle blue/green)
            palette = [self.theme["YELLOW"], self.theme["PURPLE"], self.theme["RED"], self.theme["BLUE"], self.theme["GREEN"]]

            enabled_periods = cfg.get("chart_ma_enabled_periods")
            if not isinstance(enabled_periods, list):
                enabled_periods = list(periods)

            for j, n in enumerate(periods[:5]):
                if len(closes) < n:
                    continue
                is_enabled = int(n) in set(int(p) for p in enabled_periods)
                series_full = _ma(closes_full, n)
                # TradingView-like warmup for EMA: hide first (n-1) values
                if ma_mode == "EMA" and len(series_full) >= n:
                    series_full[: n - 1] = np.nan
                series = series_full[start:]
                color = palette[j % len(palette)]
                if is_enabled:
                    ln, = ax_price.plot(x, series, color=color, linewidth=2.0, alpha=0.90)
                    # Allow toggling by clicking directly on the MA line in the chart
                    try:
                        ln.set_picker(5)  # points tolerance
                        self._pick_map[ln] = ("ma", int(n))
                    except Exception:
                        pass
                # last value
                last = series[-1] if len(series) else np.nan
                value_txt = self._fmt_price(last) if is_enabled else "OFF"
                # Dim the label when disabled
                c = color if is_enabled else self.theme["MUTED"]
                indicator_items.append(
                    (f"{ma_mode}{n} close", value_txt, c, {"kind": "ma", "period": int(n)})
                )

        # SL/TP lines
        if (
            coin.position != "NONE"
            and (not np.isnan(coin.entry_price))
            and (not np.isnan(coin.sl_price))
            and (not np.isnan(coin.tp_price))
        ):
            ax_price.axhline(
                coin.entry_price, linestyle="--", linewidth=1.0, alpha=0.70, color=self.theme["BLUE"]
            )
            ax_price.axhline(coin.sl_price, linestyle="--", linewidth=1.2, alpha=0.90, color=self.theme["RED"])
            ax_price.axhline(coin.tp_price, linestyle="--", linewidth=1.2, alpha=0.90, color=self.theme["GREEN"])

        # RSI panel
        if ax_rsi is not None:
            ov = (cfg.get("coin_overrides", {}) or {}).get(coin.ticker, {}) or {}
            rsi_len = int(ov.get("rsi_len", cfg.get("rsi_len", 14)))

            rsi_full = TA.rsi_wilder(closes_full, rsi_len)
            rsi_series = rsi_full[start:]
            try:
                indicator_items.append((f"RSI {rsi_len}", f"{float(rsi_series[-1]):.2f}", self.theme["TEXT"], None))
            except Exception:
                pass
            ax_rsi.set_ylim(0, 100)
            ax_rsi.set_title("RSI + Thresholds", fontsize=10, color=self.theme["TEXT"])
            ax_rsi.plot(x, rsi_series, color=self.theme["TEXT"], linewidth=1.5, alpha=0.95, label=f"RSI {rsi_len}")

            ax_rsi.axhline(30, linestyle="--", linewidth=0.9, alpha=0.55, color=self.theme["MUTED"])
            ax_rsi.axhline(70, linestyle="--", linewidth=0.9, alpha=0.55, color=self.theme["MUTED"])
            ax_rsi.axhline(50, linestyle=":", linewidth=0.8, alpha=0.40, color=self.theme["MUTED"])

            if not np.isnan(coin.longThr60):
                ax_rsi.axhline(
                    coin.longThr60, linestyle="--", linewidth=1.1, alpha=0.90, color=self.theme["GREEN"]
                )
            if not np.isnan(coin.shortThr60):
                ax_rsi.axhline(
                    coin.shortThr60, linestyle="--", linewidth=1.1, alpha=0.90, color=self.theme["RED"]
                )

            ax_rsi.legend(loc="upper left", fontsize=8, framealpha=0.10)

        # MACD panel
        if ax_macd is not None:
            macd_fast = int(cfg.get("macd_fast", 12))
            macd_slow = int(cfg.get("macd_slow", 26))
            macd_sig = int(cfg.get("macd_signal", 9))

            macd_full, sig_full, hist_full = TA.macd(closes_full, macd_fast, macd_slow, macd_sig)
            macd_line = macd_full[start:]
            sig_line = sig_full[start:]
            hist = hist_full[start:]

            try:
                indicator_items.append(("MACD", f"{float(macd_line[-1]):.4f}", self.theme["BLUE"], None))
                indicator_items.append(("Signal", f"{float(sig_line[-1]):.4f}", self.theme["YELLOW"], None))
            except Exception:
                pass

            ax_macd.set_title("MACD", fontsize=10, color=self.theme["TEXT"])
            ax_macd.axhline(0, linewidth=0.8, alpha=0.6, color=self.theme["MUTED"])
            ax_macd.plot(x, macd_line, color=self.theme["BLUE"], linewidth=1.2, alpha=0.95, label="MACD")
            ax_macd.plot(x, sig_line, color=self.theme["YELLOW"], linewidth=1.1, alpha=0.90, label="Signal")
            ax_macd.bar(x, hist, width=0.8, alpha=0.35)
            ax_macd.legend(loc="upper left", fontsize=8, framealpha=0.10)

        # TradingView-like indicator readout (top-left)
        try:
            self._draw_indicator_readout(ax_price, indicator_items)
        except Exception:
            pass


        axes = [a for a in (ax_price, ax_vol, ax_rsi, ax_macd) if a is not None]
        for ax in axes[:-1]:
            ax.tick_params(labelbottom=False)

        # Kein subplots_adjust / tight_layout (vermeidet Warnungen mit constrained_layout)
        self.canvas.draw_idle()
        # Compute click hitboxes for the indicator readout (pixel coords)
        try:
            self.canvas.draw()
            renderer = self.canvas.get_renderer()
            hits = []
            for a, kind, payload in getattr(self, "_pending_readout_hits", []) or []:
                try:
                    bb = a.get_window_extent(renderer=renderer)
                    hits.append((bb.bounds[0], bb.bounds[1], bb.bounds[0] + bb.bounds[2], bb.bounds[1] + bb.bounds[3], kind, payload))
                except Exception:
                    continue
            # store as (x0,y0,x1,y1)
            self._readout_hits = [((x0,y0,x1,y1), kind, payload) for (x0,y0,x1,y1, kind, payload) in hits]
        except Exception:
            self._readout_hits = []
