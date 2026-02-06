# -*- coding: utf-8 -*-
from __future__ import annotations

"""
TEMTO v2 GUI launcher (scripts/run_gui.py)

Fixes:
- No GUI crash when loading coin overrides (profile_var is created AFTER Tk root).
- Adds Aggression Profile selector (Aggressiv/Normal/Konservativ) and Leverage input for Backtest dashboard.
- Adds SAFE Paper Trading (fake money) feed + equity/PnL in GUI.
- Fixes WS state callback to accept either status messages OR (symbol, change_24h, volume_24h).
- Fixes SyntaxError caused by f\"...\" and undefined act.
"""

import os
import datetime
import json
import sys
import logging

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "src")
USER_DATA = os.path.join(ROOT, "user_data")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

logger = logging.getLogger("cryptovision.gui")
import threading
import time
from datetime import datetime
import json

import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates
from matplotlib.ticker import MaxNLocator
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from cryptovision_temto.core.config import load_config, save_config
from cryptovision_temto.core.settings import Settings  # v5 façade
from cryptovision_temto.core.logging_setup import setup_logging
from cryptovision_temto.core.models import CoinData
from cryptovision_temto.core.journal import EventJournal
from cryptovision_temto.signals.router import SignalRouter
from cryptovision_temto.paper.trader import PaperTrader
from cryptovision_temto.paper.forecast import forecast_profit
from cryptovision_temto.engine.compute import compute_one_coin
from cryptovision_temto.marketdata.binance_rest import APIManager
from cryptovision_temto.marketdata.binance_ws import PriceStreamer
from cryptovision_temto.gui.chart import ChartPanel
from cryptovision_temto.gui.windows import PionexFuturesWindow, CoinStrategyWindow, BacktestDashboardWindow
from cryptovision_temto.gui.theme import THEME, apply_ttk_theme, load_logo_image
from cryptovision_temto.core.strategy_matrix import build_coin_overrides
from cryptovision_temto.version import VERSION
from cryptovision_temto.core.selftest import run_selftest, log_selftest_result


# Theme moved to cryptovision_temto.gui.theme (single source of truth)

PRICE_DECIMALS = {
    "BTCUSDT": 2,
    "ETHUSDT": 2,
    "NEARUSDT": 5,
    "SUIUSDT": 5,
    "SOLUSDT": 3,
    "AVAXUSDT": 3,
    "XRPUSDT": 5,
    "ADAUSDT": 5,
    "XLMUSDT": 5,
    "SHIBUSDT": 8,
}

PROFILE_LABELS = {
    "Aggressiv": "Aggressiv",
    "Normal": "Normal",
    "Konservativ": "Konservativ",
    "OPTIMIZED 2026": "OPTIMIZED 2026",
}


class CryptoVisionApp:
    def __init__(self):
        setup_logging(os.path.join(ROOT, 'gui.log'), also_console=True)

        # Load config FIRST
        # v5: load settings (backwards compatible: self.config is still the dict)
        self.settings = Settings.load()
        self.config = self.settings.data
        os.makedirs(USER_DATA, exist_ok=True)

        # Paper trading (safe default: enabled)
        self.paper = PaperTrader(self.config)
        self.paper_mode_value: bool = bool(self.config.get("paper_mode", True))
        self.paper_start_balance: float = float(self.config.get("paper_start_balance_usdt", 1000.0) or 1000.0)

        # ---- Profile/leverage must be plain values before Tk vars exist ----
        self.profile_name: str = str(self.config.get("aggression_profile", "Normal"))
        if self.profile_name not in PROFILE_LABELS:
            self.profile_name = "Normal"

        self.leverage_value: float = float(self.config.get("leverage", 1.0) or 1.0)
        if self.leverage_value <= 0:
            self.leverage_value = 1.0


        # Coin overrides toggle (plain value; Tk var is created later)
        self.use_coin_overrides_value: bool = bool(self.config.get("use_coin_overrides", False))
        # Coin overrides are built after Tk variables exist (profile_var / var_use_coin_overrides)
        self.config["coin_overrides"] = {}

        self.root = tk.Tk()
        self.root.title(f"CryptoVision TEMTO – v{VERSION}")
        self.root.geometry("1780x980")
        self.root.minsize(1400, 780)

        # Optional: maximize on open (helps with Windows DPI scaling)
        try:
            if bool(self.config.get("window_maximize_on_open", False)):
                self.root.state("zoomed")
        except Exception:
            pass

        # v4.6: crash-proof Tk callbacks (log + show message instead of silent white windows)
        try:
            self.root.report_callback_exception = self._report_tk_exception
        except Exception:
            pass

        # Optional branding assets
        self._logo_img = load_logo_image(self.root)

        # Tk variables (now safe)
        self.profile_var = tk.StringVar(value=self.profile_name)
        self.leverage_var = tk.StringVar(value=f"{self.leverage_value:g}")

        self.paper_mode_var = tk.BooleanVar(value=bool(self.paper_mode_value))
        self.paper_equity_var = tk.StringVar(value=f"Paper Equity: ${self.paper_start_balance:,.2f}")
        self.paper_pnl_var = tk.StringVar(value="Paper PnL: $0.00")
        self.paper_pos_var = tk.StringVar(value="Paper Pos: 0")
        self.paper_mode_var.trace_add("write", lambda *_: self._on_toggle_paper_mode())

        # Per-coin overrides toggle
        self.var_use_coin_overrides = tk.BooleanVar(value=bool(self.use_coin_overrides_value))
        self.var_use_coin_overrides.trace_add("write", lambda *_: self._on_toggle_coin_overrides())

        # Build initial coin overrides based on current toggle + profile
        if bool(self.var_use_coin_overrides.get()):
            try:
                self.config["coin_overrides"] = build_coin_overrides(os.path.join(ROOT, "config"), profile=self.profile_var.get())
            except Exception as e:
                logger.exception("Failed to build initial coin overrides: %s", e)
                self.config["coin_overrides"] = {}
        else:
            self.config["coin_overrides"] = {}

        self.api = APIManager()

        self.running = True
        self.paused = False

        self.coins: dict[str, CoinData] = {}
        self.selected_ticker: str | None = None

        self.filter_var = tk.StringVar(value="ALL")
        self.search_var = tk.StringVar(value="")

        self.var_show_ema = tk.BooleanVar(value=bool(self.config.get("chart_show_ema", True)))

        # MA period toggles (GUI checkboxes). Persisted via config: chart_ma_enabled_periods
        try:
            _ma_periods = self.config.get("chart_ma_periods", [7, 25, 99])
            _ma_periods = [int(p) for p in _ma_periods]
        except Exception:
            _ma_periods = [7, 25, 99]
        _enabled = self.config.get("chart_ma_enabled_periods")
        if not isinstance(_enabled, list):
            _enabled = list(_ma_periods)
        try:
            _enabled_set = set(int(p) for p in _enabled)
        except Exception:
            _enabled_set = set(_ma_periods)

        self.var_ma7 = tk.BooleanVar(value=(7 in _enabled_set))
        self.var_ma25 = tk.BooleanVar(value=(25 in _enabled_set))
        self.var_ma99 = tk.BooleanVar(value=(99 in _enabled_set))
        self.var_show_rsi = tk.BooleanVar(value=bool(self.config.get("chart_show_rsi", True)))
        self.var_show_macd = tk.BooleanVar(value=bool(self.config.get("chart_show_macd", True)))
        self.var_show_volume = tk.BooleanVar(value=bool(self.config.get("chart_show_volume", True)))
        # Chart timeframe selector (visual only; strategy unaffected)
        _tf = str(self.config.get("chart_timeframe", "60m") or "60m")
        if _tf not in ("15m", "60m", "240m"):
            _tf = "60m"
        self.var_chart_tf = tk.StringVar(value=_tf)
        self.var_chart_tf.trace_add("write", self._on_change_chart_tf)


        self.clock_var = tk.StringVar(value="—")
        self.status_var = tk.StringVar(value="Bereit...")
        self.overrides_status_var = tk.StringVar(value="Overrides: —")
        self.profile_status_var = tk.StringVar(value="Profil: —")
        self.last_loaded_var = tk.StringVar(value="Letztes Laden: —")
        self.config_file_var = tk.StringVar(value="Config: —")
        self.overrides_file_var = tk.StringVar(value="Overrides-Datei: —")
        self.price_source_var = tk.StringVar(value="Price: —")
        self.price_last_update_var = tk.StringVar(value="Last price: —")
        # Run-status vars (mode/execution/data safety)
        self.mode_status_var = tk.StringVar(value="Mode: —")
        self.exec_status_var = tk.StringVar(value="Execution: —")
        self.data_status_var = tk.StringVar(value="Data: —")
        self.sl_required_var = tk.StringVar(value="SL: REQUIRED")
        self.alert_var = tk.StringVar(value="Alerts: OK")
        self._last_alert_level = "OK"


        # Dashboard vars
        self.db_coin = tk.StringVar(value="—")
        self.db_price = tk.StringVar(value="—")
        self.db_change = tk.StringVar(value="—")
        self.db_volume = tk.StringVar(value="—")
        self.db_position = tk.StringVar(value="—")
        self.db_signal_now = tk.StringVar(value="—")
        self.db_last_event = tk.StringVar(value="—")
        self.db_last_age = tk.StringVar(value="—")
        self.db_sl = tk.StringVar(value="—")
        self.db_tp = tk.StringVar(value="—")
        self.db_rsi = tk.StringVar(value="—")
        self.db_thr = tk.StringVar(value="—")

        self.journal = EventJournal(self.config.get("journal_file", "events_journal.csv"))

        # Phase 1.2: Central Signal Router (1 signal -> 1 log -> 1 push)
        self.signal_router = SignalRouter(
            self.config,
            self.journal,
            state_file=os.path.join(USER_DATA, "signal_router_state.json"),
            audit_file=os.path.join(USER_DATA, "signal_audit.jsonl"),
        )

        # Paper equity curve buffers (GUI-only)
        self._paper_curve_ts: list[datetime] = []
        self._paper_curve_eq: list[float] = []

        self._apply_theme()
        self._build_ui()
        # Phase 1.3: live monitoring (audit tail refresh)
        self._schedule_audit_refresh()
        # Hard safety gate for LIVE mode (requires credentials/config). Falls back to PAPER if blocked.
        self._enforce_live_safety()
        self._update_run_status()
        self._refresh_source_status()

        # init paper UI display
        try:
            self._update_paper_ui()
        except Exception:
            pass

        self._init_coins()

        # WS streamer
        self.streamer = PriceStreamer(
            symbols=list(self.coins.keys()),
            on_price=lambda sym, price: self._on_ws_price(sym, price),
            # IMPORTANT: on_state can emit either "status string" OR (symbol, change_24h, volume_24h)
            on_state=self._on_ws_state,
        )

        self._tick_clock()
        self._start_price_stream()
        self._start_indicator_loop()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------------- theme ----------------
    def _apply_theme(self):
        apply_ttk_theme(self.root, THEME)

    # ---------------- config helpers ----------------
    
    def _save_coin_overrides_user_data(self):
        try:
            os.makedirs(USER_DATA, exist_ok=True)
            prof = self.profile_var.get() if hasattr(self, "profile_var") else None
            fname = f"coin_overrides_{prof}.json" if prof else "coin_overrides.json"
            path = os.path.join(USER_DATA, fname)
            data = self.config.get("coin_overrides", {}) or {}
            # store only dict
            if isinstance(data, dict):
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                logger.info("Saved user coin overrides -> %s (%d coins)", path, len(data))
        except Exception as e:
            logger.exception("Failed saving user coin overrides: %s", e)

    def _bring_to_front(self, win):
        """Ensure a child toplevel is visible and not hidden behind other windows."""
        try:
            win.transient(self.root)
        except Exception:
            pass
        try:
            win.lift()
            win.focus_force()
            # Temporarily keep on top to avoid being hidden behind other windows / dropdowns.
            win.attributes("-topmost", True)
            win.after(200, lambda: win.attributes("-topmost", False))
        except Exception:
            pass
    def _save_config(self):
        """Persist GUI state to disk (v5: via Settings façade)."""
        # Persist profile + leverage + paper mode
        try:
            self.settings.set("aggression_profile", self.profile_var.get())
        except Exception:
            self.config["aggression_profile"] = self.profile_var.get()

        try:
            lev = float(str(self.leverage_var.get()).replace(",", "."))
        except Exception:
            lev = 1.0
        try:
            self.settings.set("leverage", lev)
        except Exception:
            self.config["leverage"] = lev

        pm = bool(self.paper_mode_var.get())
        ov = bool(self.var_use_coin_overrides.get())
        try:
            self.settings.set("paper_mode", pm)
            self.settings.set("use_coin_overrides", ov)
        except Exception:
            self.config["paper_mode"] = pm
            self.config["use_coin_overrides"] = ov

        # Persist per-coin override user edits if they were made via GUI
        if bool((self.config or {}).get("_coin_overrides_from_gui", False)):
            self._save_coin_overrides_user_data()

        try:
            # Preferred v5 path
            self.settings.save()
        except Exception as e:
            # Fallback: still proceed to save legacy JSON config
            print(f"[GUI] settings.save() failed: {e}")

        # Derive legacy live flag from mode for safety
        self.config["allow_live_trading"] = (self.config.get("mode") == "live")
        save_config(self.config)

        self._refresh_source_status()

    def _refresh_source_status(self):
        try:
            ov_on = bool(self.var_use_coin_overrides.get())
        except Exception:
            ov_on = bool(self.config.get("use_coin_overrides", False))
        self.overrides_status_var.set(f"Overrides: {'AN (GUI)' if ov_on else 'AUS (Console)'}")
        self.profile_status_var.set(f"Profil: {self.profile_var.get() if hasattr(self,'profile_var') else self.config.get('aggression_profile','—')}")
        try:
            from cryptovision_temto.core.constants import CONFIG_FILE
            cfg_path = os.path.join(ROOT, CONFIG_FILE)
        except Exception:
            cfg_path = os.path.join(ROOT, 'cryptovision_temto_config.json')
        self.config_file_var.set(f"Config: {cfg_path}")
        prof = self.profile_var.get() if hasattr(self, 'profile_var') else None
        ov_path = os.path.join(USER_DATA, f"coin_overrides_{prof or 'default'}.json")
        self.overrides_file_var.set(f"Overrides-Datei: {ov_path}")
        try:
            self.last_loaded_var.set(f"Letztes Laden: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        except Exception:
            pass

        try:
            self._update_run_status()
        except Exception:
            pass

    def _update_run_status(self):
        """Update mode/execution/data/SL status indicators."""
        try:
            mode = str((self.config or {}).get("mode", "paper")).strip().lower()
        except Exception:
            mode = "paper"
        if mode not in ("backtest", "paper", "live"):
            mode = "paper"
        self.mode_status_var.set(f"Mode: {mode.upper()}")

        provider = str((self.config or {}).get("execution_provider", "pionex")).strip().lower()
        if mode == "backtest":
            exec_txt = "BACKTEST"
        elif mode == "paper":
            exec_txt = "PAPER"
        else:
            exec_txt = provider.upper()
        self.exec_status_var.set(f"Execution: {exec_txt}")

        try:
            data_mode = "BINANCE WS" if getattr(self, "streamer", None) is not None else "BINANCE REST"
        except Exception:
            data_mode = "BINANCE"
        self.data_status_var.set(f"Data: {data_mode}")

        self.sl_required_var.set("SL: REQUIRED")

    def _enforce_live_safety(self):
        """
        Hard safety gate:
          - Live mode is blocked unless execution credentials/config are present.
          - If blocked, it auto-falls back to PAPER and disables live trading flags.
        """
        cfg = self.config or {}
        mode = str(cfg.get("mode", "paper")).strip().lower()
        if mode != "live":
            return

        provider = str(cfg.get("execution_provider", "pionex")).strip().lower()

        def _block(reason: str):
            try:
                from tkinter import messagebox as _mb
                _mb.showerror("LIVE MODE BLOCKED", reason)
            except Exception:
                pass
            cfg["mode"] = "paper"
            cfg["paper_mode"] = True
            cfg["allow_live_trading"] = False
            try:
                self.paper_mode_var.set(True)
            except Exception:
                pass
            try:
                self.status_var.set("LIVE BLOCKED → PAPER")
            except Exception:
                pass
            try:
                self._update_run_status()
            except Exception:
                pass
            try:
                save_config(cfg)
            except Exception:
                pass

        if provider == "binance":
            api_key = str(cfg.get("binance_api_key", "") or os.environ.get("BINANCE_API_KEY", "")).strip()
            api_secret = str(cfg.get("binance_api_secret", "") or os.environ.get("BINANCE_API_SECRET", "")).strip()
            if not api_key or not api_secret:
                _block("Binance Execution benötigt API Key + Secret.\n\nFehlt: binance_api_key / binance_api_secret (oder ENV BINANCE_API_KEY / BINANCE_API_SECRET).")
                return
        else:
            bots = (cfg.get("pionex_futures_bots", {}) or {})
            enabled = []
            for sym, b in bots.items():
                try:
                    if bool((b or {}).get("enabled", False)):
                        enabled.append((sym, b))
                except Exception:
                    continue
            if not enabled:
                _block("Pionex Execution benötigt mindestens einen aktivierten Bot in 'pionex_futures_bots'.\n\nAktiviere mindestens 1 Symbol mit enabled=true und setze url + signal_type.")
                return
            for sym, b in enabled:
                url = str((b or {}).get("url", "")).strip()
                st = str((b or {}).get("signal_type", "")).strip()
                if not url or not st:
                    _block(f"Pionex Bot '{sym}' ist enabled, aber url/signal_type fehlt.")
                    return

    def _reload_after_settings(self):
        # Refresh coin_overrides after user changes coin settings
        if bool(self.config.get("_coin_overrides_from_gui", False)):
            # Keep GUI-saved coin_overrides as-is
            pass
        else:
            self.config["coin_overrides"] = build_coin_overrides(os.path.join(ROOT, "config"), profile=self.profile_var.get())

        self._init_coins()
        try:
            self.streamer.stop()
        except Exception:
            pass

        self.streamer = PriceStreamer(
            symbols=list(self.coins.keys()),
            on_price=lambda sym, price: self._on_ws_price(sym, price),
            on_state=self._on_ws_state,
        )
        self._start_price_stream()
        self._update_tree()
        self._update_dashboard_selected()
        self._update_chart()

    def _on_toggle_coin_overrides(self):
        """Toggle per-coin overrides on/off and persist to config."""
        try:
            enabled = bool(self.var_use_coin_overrides.get())
        except Exception:
            enabled = False
        self.config["use_coin_overrides"] = enabled
        logger.info("GUI: use_coin_overrides=%s", enabled)
        # When disabled, engine/backtest fall back to global thresholds in config
        if enabled:
            try:
                self.config["coin_overrides"] = build_coin_overrides(os.path.join(ROOT, "config"), profile=self.profile_var.get())
            except Exception as e:
                logger.exception("Failed to build coin overrides: %s", e)
                self.config["coin_overrides"] = {}
        else:
            self.config["coin_overrides"] = {}
        self._save_config()
        self._refresh_source_status()

    def _on_profile_change(self, _evt=None):
        """Rebuild coin overrides for the selected aggression profile."""
        try:
            prof = self.profile_var.get()
        except Exception:
            prof = None
        logger.info("GUI: profile change -> %s", prof)
        try:
            self.config["coin_overrides"] = build_coin_overrides(os.path.join(ROOT, "config"), profile=prof)
        except Exception as e:
            logger.exception("Failed to rebuild coin overrides for profile %s: %s", prof, e)
            self.config["coin_overrides"] = {}

        # Apply profile presets (optional): leverage / paper trade size etc.
        # Presets live in config under key "profiles".
        try:
            presets = (self.config or {}).get("profiles", {}) or {}
            p = presets.get(str(prof), {}) or {}
            if "leverage" in p:
                try:
                    self.leverage_var.set(str(float(p.get("leverage"))))
                except Exception:
                    pass
            # Keep config in sync (save_config will persist).
            if "leverage" in p:
                try:
                    self.config["leverage"] = float(p.get("leverage"))
                except Exception:
                    pass
        except Exception:
            pass
        self._save_config()
        self._manual_refresh()

    # ---------------- UI ----------------
        self._refresh_source_status()

    def _open_backtest_dashboard(self):
        try:
            cfg = dict(getattr(self, "config", {}) or {})
        except Exception as e:
            logger.exception("Failed to open window _open_backtest_dashboard: %s", e)
            try:
                from tkinter import messagebox
                messagebox.showerror("Fehler", f"Fenster konnte nicht geöffnet werden. Details in gui.log\n\n{e}")
            except Exception:
                pass
        try:
            cfg["leverage"] = float(str(self.leverage_var.get()).replace(",", "."))
        except Exception:
            cfg["leverage"] = 1.0
        BacktestDashboardWindow(self.root, theme=THEME, cfg=cfg)

    def _on_toggle_ema(self, *args, **kwargs):
        # v5.0.1: route config mutations through Settings façade
        try:
            self.settings.set("chart_show_ema", bool(self.var_show_ema.get()))
        except Exception:
            # keep backwards compatibility if Settings isn't available for any reason
            self.config["chart_show_ema"] = bool(self.var_show_ema.get())
        self._save_config()
        self._update_chart()

    def _on_toggle_ma_period(self, period: int, var: tk.BooleanVar):
        """Toggle a single MA period (visual only). Uses chart_ma_enabled_periods."""
        try:
            periods = self.config.get("chart_ma_periods", [7, 25, 99])
            periods = [int(p) for p in periods]
        except Exception:
            periods = [7, 25, 99]

        enabled = self.config.get("chart_ma_enabled_periods")
        if not isinstance(enabled, list):
            enabled = list(periods)
        try:
            enabled_set = set(int(p) for p in enabled)
        except Exception:
            enabled_set = set(periods)

        if bool(var.get()):
            enabled_set.add(int(period))
        else:
            enabled_set.discard(int(period))

        # Persist sorted for stable diffs
        try:
            self.settings.set("chart_ma_enabled_periods", sorted(enabled_set))
        except Exception:
            self.config["chart_ma_enabled_periods"] = sorted(enabled_set)

        # Convenience: if nothing enabled, hide MA overlays (master switch off)
        if len(enabled_set) == 0:
            try:
                self.settings.set("chart_show_ema", False)
            except Exception:
                self.config["chart_show_ema"] = False
            try:
                self.var_show_ema.set(False)
            except Exception:
                pass
        else:
            try:
                self.settings.set("chart_show_ema", True)
            except Exception:
                self.config["chart_show_ema"] = True
            try:
                self.var_show_ema.set(True)
            except Exception:
                pass

        self._save_config()
        self._update_chart()

    def _on_toggle_rsi_chart(self, *args, **kwargs):
        try:
            self.settings.set("chart_show_rsi", bool(self.var_show_rsi.get()))
        except Exception:
            self.config["chart_show_rsi"] = bool(self.var_show_rsi.get())
        self._save_config()
        self._update_chart()

    def _on_toggle_macd_chart(self, *args, **kwargs):
        try:
            self.settings.set("chart_show_macd", bool(self.var_show_macd.get()))
        except Exception:
            self.config["chart_show_macd"] = bool(self.var_show_macd.get())
        self._save_config()
        self._update_chart()

    def _on_toggle_volume(self, *args, **kwargs):
        try:
            self.settings.set("chart_show_volume", bool(self.var_show_volume.get()))
        except Exception:
            self.config["chart_show_volume"] = bool(self.var_show_volume.get())
        self._save_config()
        self._update_chart()

    
    def _on_change_chart_tf(self, *args, **kwargs):
        try:
            self.settings.set("chart_timeframe", str(self.var_chart_tf.get() or "60m"))
        except Exception:
            self.config["chart_timeframe"] = str(self.var_chart_tf.get() or "60m")
        self._save_config()
        self._update_chart()

    
    def _report_tk_exception(self, exc, val, tb):
        try:
            logger.exception("Tk callback exception: %s", val, exc_info=(exc, val, tb))
        except Exception:
            pass
        try:
            from tkinter import messagebox as _mb
            _mb.showerror("GUI Fehler", f"Ein Fehler ist aufgetreten. Details in gui.log\n\n{val}")
        except Exception:
            pass

    def _build_ui(self):
        header = ttk.Frame(self.root)
        header.pack(fill="x", padx=12, pady=(10, 5))
        if self._logo_img is not None:
            ttk.Label(header, image=self._logo_img).pack(side="left", padx=(0, 10))
            ttk.Label(header, text="TEMTO", font=("Segoe UI", 15, "bold")).pack(side="left")
        else:
            ttk.Label(header, text="TEMTO", font=("Segoe UI", 15, "bold")).pack(side="left")
        ttk.Label(header, text="Trading Console", foreground=THEME["MUTED"]).pack(side="left", padx=(10, 0))
        ttk.Label(header, textvariable=self.status_var).pack(side="right", padx=12)
        ttk.Label(header, textvariable=self.clock_var).pack(side="right", padx=12)

        top = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        top.pack(fill="both", expand=True, padx=10, pady=5)

        # v4.7.5 status bar (source-of-truth indicators)
        statusbar = ttk.Frame(self.root)
        statusbar.pack(fill="x", padx=10, pady=(0, 8))
        ttk.Label(statusbar, textvariable=self.overrides_status_var).pack(side="left", padx=(0, 18))
        ttk.Label(statusbar, textvariable=self.profile_status_var).pack(side="left", padx=(0, 18))
        ttk.Label(statusbar, textvariable=self.last_loaded_var).pack(side="left", padx=(0, 18))
        ttk.Label(statusbar, textvariable=self.config_file_var).pack(side="left", padx=(0, 18))
        ttk.Label(statusbar, textvariable=self.overrides_file_var).pack(side="left", padx=(0, 18))
        ttk.Label(statusbar, textvariable=self.mode_status_var).pack(side="left", padx=(0, 18))
        ttk.Label(statusbar, textvariable=self.exec_status_var).pack(side="left", padx=(0, 18))
        ttk.Label(statusbar, textvariable=self.data_status_var).pack(side="left", padx=(0, 18))
        ttk.Label(statusbar, textvariable=self.sl_required_var).pack(side="left", padx=(0, 18))
        # Phase 1.3: Monitoring/Alerts (router send status)
        self._alert_label = tk.Label(statusbar, textvariable=self.alert_var, bg=THEME["UI_BG"], fg=THEME["GREEN"])
        self._alert_label.pack(side="right", padx=(18, 0))


        left = ttk.PanedWindow(top, orient=tk.VERTICAL)
        top.add(left, weight=7)

        right = ttk.PanedWindow(top, orient=tk.VERTICAL)
        top.add(right, weight=3)

        controls = ttk.Frame(left)
        left.add(controls, weight=1)

        controls_top = ttk.Frame(controls)
        controls_top.pack(fill="x")
        controls_bottom = ttk.Frame(controls)
        controls_bottom.pack(fill="x", pady=(6,0))

        ttk.Label(controls_top, text="Filter:").pack(side="left", padx=(0, 6))
        cb = ttk.Combobox(
            controls_top, textvariable=self.filter_var,
            values=["ALL", "LONG", "SHORT", "EXIT", "ERROR"],
            width=10, state="readonly"
        )
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda e: self._update_tree())

        ttk.Label(controls_top, text="Suche:").pack(side="left", padx=(12, 6))
        entry = ttk.Entry(controls_top, textvariable=self.search_var, width=18)
        entry.pack(side="left")
        entry.bind("<KeyRelease>", lambda e: self._update_tree())

        ttk.Button(controls_top, text="Pionex Futures", command=self._open_pionex_futures_window).pack(side="left", padx=10)
        ttk.Button(controls_top, text="Coin RSI", command=self._open_coin_strategy_window).pack(side="left", padx=10)
        ttk.Button(controls_top, text="Test Override", command=self._test_coin_override).pack(side="left", padx=10)
        ttk.Button(controls_top, text="Backtest", style="Temto.Primary.TButton", command=self._open_backtest_dashboard).pack(side="left", padx=10)

        # Profile selector + leverage
        ttk.Label(controls_top, text="Profil:").pack(side="left", padx=(16, 6))
        prof = ttk.Combobox(
            controls_top, textvariable=self.profile_var,
            values=list(PROFILE_LABELS.keys()), width=12, state="readonly"
        )
        prof.pack(side="left")
        prof.bind("<<ComboboxSelected>>", self._on_profile_change)

        ttk.Label(controls_top, text="Hebel:").pack(side="left", padx=(12, 6))
        lev = ttk.Entry(controls_top, textvariable=self.leverage_var, width=6)
        lev.pack(side="left")
        ttk.Label(controls_top, text="x").pack(side="left", padx=(2, 12))


        ttk.Checkbutton(controls_bottom, text="EMA Linien", variable=self.var_show_ema, command=self._on_toggle_ema).pack(side="left", padx=(8, 0))
        ttk.Checkbutton(controls_bottom, text="MA7", variable=self.var_ma7,
                        command=lambda: self._on_toggle_ma_period(7, self.var_ma7)).pack(side="left", padx=(8, 0))
        ttk.Checkbutton(controls_bottom, text="MA25", variable=self.var_ma25,
                        command=lambda: self._on_toggle_ma_period(25, self.var_ma25)).pack(side="left", padx=(6, 0))
        ttk.Checkbutton(controls_bottom, text="MA99", variable=self.var_ma99,
                        command=lambda: self._on_toggle_ma_period(99, self.var_ma99)).pack(side="left", padx=(6, 0))
        ttk.Checkbutton(controls_bottom, text="RSI im Chart", variable=self.var_show_rsi, command=self._on_toggle_rsi_chart).pack(side="left", padx=(10, 0))
        ttk.Checkbutton(controls_bottom, text="Volume", variable=self.var_show_volume, command=self._on_toggle_volume).pack(side="left", padx=(10, 0))
        ttk.Checkbutton(controls_bottom, text="MACD im Chart", variable=self.var_show_macd, command=self._on_toggle_macd_chart).pack(side="left", padx=(10, 0))

        ttk.Label(controls_bottom, text="Chart TF:").pack(side="left", padx=(14, 4))
        tf_box = ttk.Combobox(controls_bottom, textvariable=self.var_chart_tf, values=["15m","60m","240m"], width=6, state="readonly")
        tf_box.pack(side="left", padx=(0, 8))
        tf_box.bind("<<ComboboxSelected>>", lambda e: self._on_change_chart_tf())

        # table
        table_frame = ttk.Frame(left)
        left.add(table_frame, weight=6)

        self.columns = ("coin", "price", "change", "volume", "rsi60", "rsi240", "thr60", "thr240", "pos", "sl", "tp", "signal", "last_event")
        self.tree = ttk.Treeview(table_frame, columns=self.columns, show="headings")

        col_settings = [
            ("coin", "Coin", 220),
            ("price", "Preis", 120),
            ("change", "24h %", 70),
            ("volume", "Vol 24h", 95),
            ("rsi60", "RSI 60", 70),
            ("rsi240", "RSI 240", 70),
            ("thr60", "Thr60 L/S", 105),
            ("thr240", "Thr240 L/S", 105),
            ("pos", "Pos", 70),
            ("sl", "SL", 95),
            ("tp", "TP", 95),
            ("signal", "Signal NOW", 110),
            ("last_event", "LAST Event", 160),
        ]
        for col, text, width in col_settings:
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor="center")

        sy = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        sx = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        self.tree.tag_configure("long", foreground=THEME["TAG_LONG_FG"], background=THEME["TAG_LONG_BG"])
        self.tree.tag_configure("short", foreground=THEME["TAG_SHORT_FG"], background=THEME["TAG_SHORT_BG"])
        self.tree.tag_configure("exit", foreground=THEME["TAG_EXIT_FG"], background=THEME["TAG_EXIT_BG"])
        self.tree.tag_configure("neutral", foreground=THEME["TAG_NEUTRAL_FG"])
        self.tree.tag_configure("error", foreground=THEME["TAG_ERROR_FG"], background=THEME["TAG_ERROR_BG"])

        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # chart
        chart_frame = ttk.Frame(left)
        left.add(chart_frame, weight=8)
        self.chart = ChartPanel(chart_frame, THEME)

        # dashboard right (scrollable)
        dash_container = ttk.Frame(right)
        right.add(dash_container, weight=5)

        dash_canvas = tk.Canvas(dash_container, highlightthickness=0, bd=0)
        dash_scroll = ttk.Scrollbar(dash_container, orient="vertical", command=dash_canvas.yview)
        dash_canvas.configure(yscrollcommand=dash_scroll.set)
        dash_scroll.pack(side="right", fill="y")
        dash_canvas.pack(side="left", fill="both", expand=True)

        dash = ttk.Frame(dash_canvas, padding=12)
        dash_window = dash_canvas.create_window((0, 0), window=dash, anchor="nw")

        def _dash_on_configure(event):
            # Update scroll region and keep inner width synced to the canvas width
            dash_canvas.configure(scrollregion=dash_canvas.bbox("all"))
            dash_canvas.itemconfigure(dash_window, width=event.width)

        dash_canvas.bind("<Configure>", _dash_on_configure)

        def _dash_on_mousewheel(event):
            # Windows/macOS use event.delta; Linux uses Button-4/5
            if getattr(event, "delta", 0):
                dash_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            else:
                if getattr(event, "num", None) == 4:
                    dash_canvas.yview_scroll(-3, "units")
                elif getattr(event, "num", None) == 5:
                    dash_canvas.yview_scroll(3, "units")

        def _dash_bind_mousewheel(_event):
            dash_canvas.bind_all("<MouseWheel>", _dash_on_mousewheel)
            dash_canvas.bind_all("<Button-4>", _dash_on_mousewheel)
            dash_canvas.bind_all("<Button-5>", _dash_on_mousewheel)

        def _dash_unbind_mousewheel(_event):
            dash_canvas.unbind_all("<MouseWheel>")
            dash_canvas.unbind_all("<Button-4>")
            dash_canvas.unbind_all("<Button-5>")

        dash_canvas.bind("<Enter>", _dash_bind_mousewheel)
        dash_canvas.bind("<Leave>", _dash_unbind_mousewheel)

        ttk.Label(dash, text="Live Dashboard", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 10))
        ttk.Label(dash, textvariable=self.db_coin, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(dash, textvariable=self.db_price, font=("Segoe UI", 28, "bold")).pack(anchor="w", pady=(8, 0))
        ttk.Label(dash, textvariable=self.db_change).pack(anchor="w")
        ttk.Label(dash, textvariable=self.db_volume).pack(anchor="w")

        # Trading mode controls (moved from top bar)
        mode_box = ttk.LabelFrame(dash, text="Trading Mode", padding=(8, 6))
        mode_box.pack(fill="x", pady=(10, 0))
        ttk.Checkbutton(mode_box, text="Paper Mode", variable=self.paper_mode_var).pack(anchor="w")
        ttk.Checkbutton(mode_box, text="Pro-Coin Overrides aktiv", variable=self.var_use_coin_overrides).pack(anchor="w", pady=(2, 0))
        self.btn_paper_reset = ttk.Button(mode_box, text="Reset Paper", command=self._paper_reset)
        self.btn_paper_reset.pack(anchor="w", pady=(6, 0))
        # Reset only makes sense in paper mode
        self.btn_paper_reset.configure(state=("normal" if bool(self.paper_mode_var.get()) else "disabled"))


        # Paper Trading (fake money, safe)
        ttk.Separator(dash).pack(fill="x", pady=10)
        ttk.Label(dash, text="Paper Trading", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(dash, textvariable=self.paper_equity_var).pack(anchor="w")
        ttk.Label(dash, textvariable=self.paper_pnl_var).pack(anchor="w")
        ttk.Label(dash, textvariable=self.paper_pos_var).pack(anchor="w")

        self._paper_plot_frame = ttk.Frame(dash)
        self._paper_plot_frame.pack(fill="x", pady=(6, 0))
        self.paper_fig = Figure(figsize=(3.6, 1.4), dpi=100)
        self.paper_ax = self.paper_fig.add_subplot(111)
        self.paper_ax.set_title("Equity", fontsize=9)
        self.paper_ax.grid(True, alpha=0.25)
        # Fix overlapping x-ticks in the small equity widget
        try:
            self.paper_ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
            self.paper_ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
            self.paper_ax.tick_params(axis="x", labelsize=7, rotation=0)
        except Exception:
            pass
        self.paper_canvas = FigureCanvasTkAgg(self.paper_fig, master=self._paper_plot_frame)
        self.paper_canvas.get_tk_widget().pack(fill="x")

        # ---------- Planer (5–10 Tage) ----------
        ttk.Separator(dash).pack(fill="x", pady=10)
        planner = ttk.LabelFrame(dash, text="Planer (5–10 Tage) – Schätzung (keine Garantie)")
        planner.pack(fill="x")
        planner.columnconfigure(1, weight=1)

        self.plan_start_var = tk.StringVar(value=f"{self.paper_start_balance:g}")
        self.plan_horizon_var = tk.StringVar(value="5")
        self.plan_profile_var = tk.StringVar(value=str(self.profile_name))
        self.plan_mode_var = tk.StringVar(value="Prozent")
        self.plan_value_var = tk.StringVar(value="5")  # %
        self.plan_maxpos_var = tk.StringVar(value="3")
        self.plan_fee_var = tk.StringVar(value=str(self.config.get("planner_fee_bps", 7.5)))
        self.plan_slip_var = tk.StringVar(value=str(self.config.get("planner_slippage_bps", 5.0)))
        self.plan_lookback_var = tk.StringVar(value=str(self.config.get("planner_lookback_days", 180)))

        self.plan_out_p50 = tk.StringVar(value="—")
        self.plan_out_band = tk.StringVar(value="—")
        self.plan_out_dd = tk.StringVar(value="—")

        r = 0
        ttk.Label(planner, text="Start (USDT):").grid(row=r, column=0, sticky="w", padx=8, pady=2)
        ttk.Entry(planner, textvariable=self.plan_start_var, width=10).grid(row=r, column=1, sticky="ew", padx=8, pady=2)
        r += 1

        ttk.Label(planner, text="Horizont:").grid(row=r, column=0, sticky="w", padx=8, pady=2)
        ttk.Combobox(planner, textvariable=self.plan_horizon_var, values=["5", "10"], state="readonly", width=8)\
            .grid(row=r, column=1, sticky="w", padx=8, pady=2)
        r += 1

        ttk.Label(planner, text="Profil:").grid(row=r, column=0, sticky="w", padx=8, pady=2)
        ttk.Combobox(planner, textvariable=self.plan_profile_var, values=list(PROFILE_LABELS.keys()), state="readonly", width=12)\
            .grid(row=r, column=1, sticky="w", padx=8, pady=2)
        r += 1

        ttk.Label(planner, text="Sizing:").grid(row=r, column=0, sticky="w", padx=8, pady=2)
        ttk.Combobox(planner, textvariable=self.plan_mode_var, values=["Prozent", "Fix"], state="readonly", width=10)\
            .grid(row=r, column=1, sticky="w", padx=8, pady=2)
        r += 1

        ttk.Label(planner, text="Wert (%/USDT):").grid(row=r, column=0, sticky="w", padx=8, pady=2)
        ttk.Entry(planner, textvariable=self.plan_value_var, width=10).grid(row=r, column=1, sticky="ew", padx=8, pady=2)
        r += 1

        ttk.Label(planner, text="Max Pos:").grid(row=r, column=0, sticky="w", padx=8, pady=2)
        # NOTE: ttk.Spinbox on Windows can keep a bright arrow-button area. Use
        # tk.Spinbox to fully theme the control.
        tk.Spinbox(
            planner,
            from_=1,
            to=10,
            textvariable=self.plan_maxpos_var,
            width=8,
            bg=THEME.get("PANEL_BG", "#0F1623"),
            fg=THEME.get("TEXT", "#EAF2FF"),
            insertbackground=THEME.get("TEXT", "#EAF2FF"),
            buttonbackground=THEME.get("PANEL_BG_2", "#121C2C"),
            relief="flat",
            highlightthickness=1,
            highlightbackground=THEME.get("BORDER", "#233044"),
            highlightcolor=THEME.get("BLUE", "#58A6FF"),
        ).grid(row=r, column=1, sticky="w", padx=8, pady=2)
        r += 1

        fees_row = ttk.Frame(planner)
        fees_row.grid(row=r, column=0, columnspan=2, sticky="ew", padx=8, pady=2)
        ttk.Label(fees_row, text="Fee bps:").pack(side="left")
        ttk.Entry(fees_row, textvariable=self.plan_fee_var, width=7).pack(side="left", padx=(6, 10))
        ttk.Label(fees_row, text="Slip bps:").pack(side="left")
        ttk.Entry(fees_row, textvariable=self.plan_slip_var, width=7).pack(side="left", padx=(6, 0))
        r += 1

        ttk.Label(planner, text="Lookback (Tage):").grid(row=r, column=0, sticky="w", padx=8, pady=2)
        ttk.Entry(planner, textvariable=self.plan_lookback_var, width=10).grid(row=r, column=1, sticky="w", padx=8, pady=2)
        r += 1

        ttk.Label(planner, text="Coins (Multi):").grid(row=r, column=0, sticky="nw", padx=8, pady=2)
        self.plan_coins_list = tk.Listbox(planner, selectmode="multiple", height=6, bg=THEME["PANEL_BG"], fg=THEME["TEXT"], exportselection=False)
        self.plan_coins_list.grid(row=r, column=1, sticky="ew", padx=8, pady=2)
        r += 1

        out = ttk.LabelFrame(planner, text="Ergebnis")
        out.grid(row=r, column=0, columnspan=2, sticky="ew", padx=8, pady=(6, 4))
        out.columnconfigure(1, weight=1)
        ttk.Label(out, text="Typisch (P50):").grid(row=0, column=0, sticky="w", padx=8, pady=2)
        ttk.Label(out, textvariable=self.plan_out_p50).grid(row=0, column=1, sticky="w", padx=8, pady=2)
        ttk.Label(out, text="Band (P10 / P90):").grid(row=1, column=0, sticky="w", padx=8, pady=2)
        ttk.Label(out, textvariable=self.plan_out_band).grid(row=1, column=1, sticky="w", padx=8, pady=2)
        ttk.Label(out, text="Ø Max-DD:").grid(row=2, column=0, sticky="w", padx=8, pady=2)
        ttk.Label(out, textvariable=self.plan_out_dd).grid(row=2, column=1, sticky="w", padx=8, pady=2)
        r += 1

        ttk.Button(planner, text="Forecast berechnen", command=self._planner_forecast).grid(row=r, column=0, columnspan=2, sticky="ew", padx=8, pady=(6, 8))

        ttk.Separator(dash).pack(fill="x", pady=10)
        ttk.Label(dash, textvariable=self.db_position, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Label(dash, textvariable=self.db_signal_now, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Label(dash, textvariable=self.db_last_event).pack(anchor="w")
        ttk.Label(dash, textvariable=self.db_last_age).pack(anchor="w")
        ttk.Label(dash, textvariable=self.db_sl).pack(anchor="w")
        ttk.Label(dash, textvariable=self.db_tp).pack(anchor="w")
        ttk.Label(dash, textvariable=self.db_rsi).pack(anchor="w")
        ttk.Label(dash, textvariable=self.db_thr).pack(anchor="w")

        ttk.Separator(dash).pack(fill="x", pady=10)
        ttk.Label(dash, textvariable=self.price_source_var).pack(anchor="w")
        ttk.Label(dash, textvariable=self.price_last_update_var).pack(anchor="w")

        # events + WHY panel (tabs)
        events_frame = ttk.Frame(right, padding=12)
        right.add(events_frame, weight=5)

        nb = ttk.Notebook(events_frame)
        nb.pack(fill="both", expand=True)

        tab_events = ttk.Frame(nb)
        tab_why = ttk.Frame(nb)
        tab_audit = ttk.Frame(nb)
        nb.add(tab_events, text="Events")
        nb.add(tab_audit, text="Audit")
        nb.add(tab_why, text="WHY")

        ttk.Label(tab_events, text="Event Feed", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        self.events_list = tk.Listbox(tab_events, height=12, bg=THEME["PANEL_BG"], fg=THEME["TEXT"])
        self.events_list.pack(fill="both", expand=True)

        btns = ttk.Frame(tab_events)
        btns.pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text="Export Events CSV", command=self._export_events).pack(side="left")
        ttk.Button(btns, text="Clear Feed", command=self._clear_events).pack(side="left", padx=8)

        # --- Audit tab (Phase 1.3) ---
        ttk.Label(tab_audit, text="Router Audit (last 50)", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        audit_wrap = ttk.Frame(tab_audit)
        audit_wrap.pack(fill="both", expand=True)
        audit_scroll = ttk.Scrollbar(audit_wrap, orient="vertical")
        audit_scroll.pack(side="right", fill="y")
        self.audit_list = tk.Listbox(
            audit_wrap,
            height=12,
            bg=THEME["PANEL_BG"],
            fg=THEME["TEXT"],
            yscrollcommand=audit_scroll.set,
        )
        self.audit_list.pack(side="left", fill="both", expand=True)
        audit_scroll.config(command=self.audit_list.yview)

        audit_btns = ttk.Frame(tab_audit)
        audit_btns.pack(fill="x", pady=(8, 0))
        ttk.Button(audit_btns, text="Refresh Audit", command=self._refresh_audit_tail).pack(side="left")
        ttk.Button(audit_btns, text="Export Audit JSONL", command=self._export_audit).pack(side="left", padx=(8, 0))
        ttk.Button(audit_btns, text="Export Support Bundle ZIP", command=self._export_support_bundle).pack(side="left", padx=(8, 0))

        ttk.Label(tab_why, text="WHY Panel (warum kein Trade?)", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        self.why_text = tk.Text(tab_why, height=16, wrap="word", bg=THEME["PANEL_BG"], fg=THEME["TEXT"], insertbackground=THEME["TEXT"], relief="solid", bd=1)
        self.why_text.pack(fill="both", expand=True)
        try:
            self.why_text.configure(state="disabled")
        except Exception:
            pass

        bottom = ttk.Frame(self.root)
        bottom.pack(fill="x", padx=12, pady=8)
        self.pause_btn = ttk.Button(bottom, text="Pause", command=self._toggle_pause)
        self.pause_btn.pack(side="left", padx=5)
        ttk.Button(bottom, text="Jetzt aktualisieren", command=self._manual_refresh).pack(side="left", padx=5)

    # ---------------- windows ----------------
    def _open_pionex_futures_window(self):
        try:
            win = PionexFuturesWindow(self.root, self.config, on_save_callback=self._save_config, on_after_save=self._reload_after_settings)
            self._bring_to_front(win)
        except Exception as e:
            logger.exception("Failed to open window _open_pionex_futures_window: %s", e)
            try:
                from tkinter import messagebox
                messagebox.showerror("Fehler", f"Fenster konnte nicht geöffnet werden. Details in gui.log\n\n{e}")
            except Exception:
                pass

    def _open_coin_strategy_window(self):
        try:
            win = CoinStrategyWindow(self.root, self.config, on_save_callback=self._save_config, on_after_save=self._reload_after_settings)
            self._bring_to_front(win)
        except Exception as e:
            logger.exception("Failed to open window _open_coin_strategy_window: %s", e)
            try:
                from tkinter import messagebox
                messagebox.showerror("Fehler", f"Fenster konnte nicht geöffnet werden. Details in gui.log\n\n{e}")
            except Exception:
                pass

    # ---------------- paper helpers ----------------
    def _on_toggle_paper_mode(self, *_):
        # Persist paper mode immediately (safety)
        self.config["paper_mode"] = bool(self.paper_mode_var.get())
        # Keep canonical mode in sync
        self.config["mode"] = ("paper" if bool(self.config["paper_mode"]) else "live")
        save_config(self.config)
        self._push_feed(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} PAPER_MODE={self.config['paper_mode']}")
        logger.info("GUI: paper_mode=%s", bool(self.paper_mode_var.get()))
        if hasattr(self, "btn_paper_reset") and self.btn_paper_reset is not None:
            try:
                self.btn_paper_reset.configure(state=("normal" if bool(self.paper_mode_var.get()) else "disabled"))
            except Exception:
                pass
    def _test_coin_override(self):
        """Writes a small test override for the currently selected coin to verify that the engine reads GUI overrides."""
        try:
            coin = self.selected_ticker
            if not coin:
                # fallback: first known coin
                coin = next(iter(self.coins.keys())) if isinstance(self.coins, dict) and self.coins else None
            if not coin:
                messagebox.showwarning("Test Override", "Kein Coin ausgewählt/geladen. Bitte erst Daten laden oder einen Coin auswählen.")
                return

            # ensure overrides ON
            try:
                self.var_use_coin_overrides.set(True)
            except Exception:
                pass
            self.config["use_coin_overrides"] = True

            ov = self.config.get("coin_overrides") or {}
            if not isinstance(ov, dict):
                ov = {}
            ov.setdefault(coin, {})
            if not isinstance(ov[coin], dict):
                ov[coin] = {}

            # apply a visible but safe test change
            ov[coin].update({
                "enabled": True,
                "sl_pct": 0.01,
                "tp_pct": 0.02,
                "_test": True
            })
            # keep legacy keys for older modules (optional)
            ov[coin].setdefault("sl", ov[coin].get("sl_pct"))
            ov[coin].setdefault("tp", ov[coin].get("tp_pct"))

            self.config["coin_overrides"] = ov
            self.config["_coin_overrides_from_gui"] = True

            # persist
            self._save_coin_overrides_user_data()
            save_config(self.config)
            self._refresh_source_status()

            prof = self.profile_var.get() if hasattr(self, "profile_var") else "default"
            path = os.path.join(USER_DATA, f"coin_overrides_{prof}.json")
            logger.info("TEST override written for %s -> %s", coin, path)
            messagebox.showinfo("Test Override", f"Test-Override gespeichert für {coin}\nSL=1%  TP=2%\n\nDatei:\n{path}")
        except Exception as e:
            logger.exception("Test override failed: %s", e)
            try:
                messagebox.showerror("Test Override", f"Fehler beim Test-Override. Details in gui.log\n\n{e}")
            except Exception:
                pass


    def _paper_reset(self):
        try:
            # PaperTrader should expose reset(); if not, recreate
            if hasattr(self.paper, "reset") and callable(getattr(self.paper, "reset")):
                self.paper.reset()
            else:
                self.paper = PaperTrader(self.config)
            self._paper_curve_ts.clear()
            self._paper_curve_eq.clear()
            self._update_paper_ui()
            self._push_feed(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} PAPER RESET")
        except Exception as e:
            self._push_feed(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} PAPER RESET ERROR: {e}")

    def _update_paper_ui(self):
        # Read safe fields if PaperTrader provides them
        eq = None
        pnl = None
        pos = None

        # Common attribute names (defensive)
        for name in ("equity", "balance", "wallet"):
            if hasattr(self.paper, name):
                try:
                    eq_val = float(getattr(self.paper, name))
                    if eq_val > 0:
                        eq = eq_val
                        break
                except Exception:
                    pass

        if hasattr(self.paper, "pnl"):
            try:
                pnl = float(getattr(self.paper, "pnl"))
            except Exception:
                pnl = None

        if hasattr(self.paper, "positions"):
            try:
                pos = len(getattr(self.paper, "positions") or {})
            except Exception:
                pos = None

        if eq is None:
            eq = self.paper_start_balance

        if pnl is None:
            pnl = eq - self.paper_start_balance

        if pos is None:
            pos = 0

        self.paper_equity_var.set(f"Paper Equity: ${eq:,.2f}")
        self.paper_pnl_var.set(f"Paper PnL: ${pnl:,.2f}")
        self.paper_pos_var.set(f"Paper Pos: {pos}")

        # Update tiny chart (keep last ~240 points)
        self._paper_curve_ts.append(datetime.now())
        self._paper_curve_eq.append(float(eq))
        if len(self._paper_curve_eq) > 240:
            self._paper_curve_ts = self._paper_curve_ts[-240:]
            self._paper_curve_eq = self._paper_curve_eq[-240:]

        try:
            self.paper_ax.clear()
            self.paper_ax.set_title("Equity", fontsize=9)
            self.paper_ax.grid(True, alpha=0.25)
            self.paper_ax.plot(self._paper_curve_ts, self._paper_curve_eq, linewidth=1.2)
            self.paper_fig.tight_layout(pad=0.6)
            self.paper_canvas.draw_idle()
        except Exception:
            pass

    # ---------------- init coins ----------------
    def _init_coins(self):
        self.coins.clear()
        for ticker, meta in (self.config.get("coins", {}) or {}).items():
            if bool((meta or {}).get("enabled", False)):
                self.coins[ticker] = CoinData(ticker, (meta or {}).get("name", ticker))

        self._update_tree()
        self._refresh_planner_coins()
        children = self.tree.get_children()
        if children:
            if not self.selected_ticker or self.selected_ticker not in self.coins:
                self.tree.selection_set(children[0])
                self._on_select(None)

    def _refresh_planner_coins(self):
        """Populate planner coin list once enabled coins are known."""
        try:
            if not hasattr(self, "plan_coins_list") or self.plan_coins_list is None:
                return
            self.plan_coins_list.delete(0, "end")
            enabled = list(self.coins.keys())
            enabled.sort()
            for c in enabled:
                self.plan_coins_list.insert("end", c)
            # preselect up to 5
            for i in range(min(5, len(enabled))):
                self.plan_coins_list.selection_set(i)
        except Exception:
            pass

    def _planner_selected_coins(self) -> list[str]:
        try:
            idxs = list(self.plan_coins_list.curselection())
            coins = [self.plan_coins_list.get(i) for i in idxs]
            # cap to 8 to avoid heavy REST usage
            return coins[:8]
        except Exception:
            return []

    def _planner_forecast(self):
        """Run forecast in a thread so the UI stays responsive."""

        def worker():
            try:
                self.root.after(0, lambda: self.status_var.set("Planer: Forecast läuft…"))

                start = float(str(self.plan_start_var.get()).replace(",", "."))
                horizon = int(str(self.plan_horizon_var.get()).strip())
                maxpos = int(str(self.plan_maxpos_var.get()).strip())
                fee = float(str(self.plan_fee_var.get()).replace(",", "."))
                slip = float(str(self.plan_slip_var.get()).replace(",", "."))
                lookback = int(str(self.plan_lookback_var.get()).strip())

                prof = str(self.plan_profile_var.get()).strip()
                mode = str(self.plan_mode_var.get()).strip().lower()
                if "fix" in mode:
                    position_mode = "fixed"
                    position_value = float(str(self.plan_value_var.get()).replace(",", "."))
                else:
                    position_mode = "pct"
                    position_value = float(str(self.plan_value_var.get()).replace(",", ".")) / 100.0

                coins = self._planner_selected_coins()
                if not coins:
                    raise ValueError("Planer: Bitte Coins auswählen")

                res = forecast_profit(
                    api=self.api,
                    start_balance=start,
                    coins=coins,
                    horizon_days=horizon,
                    position_mode=position_mode,
                    position_value=position_value,
                    max_positions=maxpos,
                    fee_bps=fee,
                    slippage_bps=slip,
                    lookback_days=lookback,
                    n_sims=2000,
                    profile=prof,
                )

                def apply():
                    self.plan_out_p50.set(f"{res['p50_profit']:+.2f} USDT  ({res['p50_return']:+.2f}%)")
                    self.plan_out_band.set(
                        f"P10 {res['p10_profit']:+.2f} ({res['p10_return']:+.2f}%)  |  "
                        f"P90 {res['p90_profit']:+.2f} ({res['p90_return']:+.2f}%)"
                    )
                    self.plan_out_dd.set(f"{res['exp_max_drawdown']:.2f}% (Lookback {int(res['lookback_days'])}d)")
                    self.status_var.set("Planer: Forecast fertig")

                self.root.after(0, apply)

            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Planer / Forecast", str(e)))
                self.root.after(0, lambda: self.status_var.set("Planer: Fehler"))

        threading.Thread(target=worker, daemon=True).start()

    # ---------------- clock ----------------
    def _tick_clock(self):
        self.clock_var.set(datetime.now().strftime("%d.%m.%Y %H:%M:%S"))
        if self.running:
            self.root.after(1000, self._tick_clock)

    # ---------------- prices ----------------
    def _start_price_stream(self):
        try:
            self.price_source_var.set("Price: WebSocket (starting)")
            self.streamer.start()
        except Exception:
            self.price_source_var.set("Price: WebSocket failed")

    def _on_ws_state(self, *args):
        """
        Accepts either:
        - _on_ws_state("connected"/"reconnecting"/...)
        - _on_ws_state(symbol, change_24h, volume_24h)
        """
        try:
            if len(args) == 1:
                msg = str(args[0])
                self.root.after(0, lambda: self.price_source_var.set(f"Price: WebSocket ({msg})"))
                return

            if len(args) >= 3:
                sym = str(args[0])
                chg = float(args[1])
                vol = float(args[2])
                if sym in self.coins:
                    c = self.coins[sym]
                    c.change_24h = chg
                    c.volume_24h = vol
                    self.root.after(0, self._update_tree)
                    if self.selected_ticker == sym:
                        self.root.after(0, self._update_dashboard_selected)
        except Exception:
            # never crash GUI due to status parsing
            pass

    def _on_ws_price(self, symbol: str, price: float):
        if not self.running or self.paused:
            return
        if symbol not in self.coins:
            return
        c = self.coins[symbol]
        c.price = float(price)

        # Paper equity mark-to-market on every price tick (if PaperTrader supports it)
        try:
            prices = {cc.ticker: float(cc.price or 0.0) for cc in self.coins.values()}
            if hasattr(self.paper, "update_curve") and callable(getattr(self.paper, "update_curve")):
                self.paper.update_curve(prices)
        except Exception:
            pass

        self.root.after(0, self._update_paper_ui)
        self.root.after(0, self._update_tree)
        self.root.after(0, self._update_dashboard_selected)
        self.root.after(0, lambda: self.price_last_update_var.set(f"Last price: {datetime.now().strftime('%H:%M:%S')}"))

    # ---------------- indicator loop ----------------
    def _start_indicator_loop(self):
        def loop():
            while self.running:
                if not self.paused:
                    self._update_indicators_all()
                time.sleep(max(5, int(self.config.get("refresh_interval", 60))))
        threading.Thread(target=loop, daemon=True).start()

    def _manual_refresh(self):
        threading.Thread(target=self._update_indicators_all, daemon=True).start()

    def _update_indicators_all(self):
        self.root.after(0, lambda: self.status_var.set("Indikatoren aktualisieren..."))

        # refresh leverage from UI (safe parse)
        try:
            self.leverage_value = float(str(self.leverage_var.get()).replace(",", "."))
            if self.leverage_value <= 0:
                self.leverage_value = 1.0
        except Exception:
            self.leverage_value = 1.0

        for c in list(self.coins.values()):
            res = compute_one_coin(self.api, self.config, c)
            if res and res.event:
                # Phase 1.2: route exactly once (dedupe/cooldown/kill-switch + audit + optional push)
                try:
                    self.signal_router.cfg = self.config
                except Exception:
                    pass

                candle_ms = int(getattr(res, "candle_close_time_ms", 0) or 0)
                candle_utc = datetime.utcfromtimestamp(candle_ms / 1000.0).strftime("%Y-%m-%d %H:%M:%S") if candle_ms > 0 else ""
                rs = self.signal_router.route(
                    symbol=c.ticker,
                    event=str(res.event),
                    price=float(res.confirmed_close),
                    pos=str(c.position),
                    signal_id=str(getattr(res, "signal_id", "") or ""),
                    candle_close_time_ms=candle_ms,
                    candle_close_time_utc=candle_utc,
                )

                if rs.skipped_reason:
                    self._push_feed(
                        f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} "
                        f"{c.ticker} {res.event} skipped ({rs.skipped_reason}) id={rs.signal_id}"
                    )
                else:
                    extra = ""
                    if rs.sent:
                        extra = f" | PIONEX={'OK' if rs.send_ok else 'FAIL'} {rs.send_msg}"
                        # Alert banner (Phase 1.3)
                        if rs.send_ok:
                            self._set_alert("OK")
                        else:
                            self._set_alert("FAIL", (rs.send_msg or "PIONEX push failed"))
                        try:
                            self._refresh_audit_tail()
                        except Exception:
                            pass
                    self._push_feed(
                        f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} "
                        f"{c.ticker} {res.event} @ {res.confirmed_close:.6f} pos={c.position} id={rs.signal_id}{extra}"
                    )

                # SAFE-PAPER: simulate trades with fake money
                if bool(self.paper_mode_var.get()):
                    try:
                        # Call PaperTrader if it exposes a method for signals/events
                        act = None

                        if hasattr(self.paper, "on_signal") and callable(getattr(self.paper, "on_signal")):
                            act = self.paper.on_signal(
                                symbol=c.ticker,
                                signal=str(res.event),
                                price=float(res.confirmed_close),
                                ts=datetime.now(),
                                leverage=float(self.leverage_value),
                            )
                        elif hasattr(self.paper, "on_event") and callable(getattr(self.paper, "on_event")):
                            act = self.paper.on_event(
                                c.ticker, str(res.event), float(res.confirmed_close)
                            )

                        if act:
                            self._push_feed(
                                f"PAPER {act.get('action')} {act.get('symbol')} {act.get('side','')} "
                                f"@ {act.get('price',0):.6f} pnl={act.get('pnl',0):.2f}"
                            )
                            self.root.after(0, self._update_paper_ui)
                    except Exception:
                        pass

        self.root.after(0, self._update_tree)
        self.root.after(0, self._update_chart)
        self.root.after(0, self._update_dashboard_selected)
        self.root.after(0, lambda: self.status_var.set("LÄUFT..." if not self.paused else "PAUSE"))

    # ---------------- tree + dashboard ----------------
    def _format_price(self, ticker: str, p: float) -> str:
        if p <= 0:
            return "—"
        d = PRICE_DECIMALS.get(ticker)
        if d is not None:
            return f"${p:,.{int(d)}f}"
        return f"${p:,.2f}" if p >= 1 else f"${p:,.6f}"

    def _format_volume(self, v: float) -> str:
        if v is None or v <= 0:
            return "—"
        if v >= 1e9:
            return f"{v/1e9:,.2f}B$"
        if v >= 1e6:
            return f"{v/1e6:,.2f}M$"
        if v >= 1e3:
            return f"{v/1e3:,.0f}K$"
        return f"{v:,.0f}$"

    def _passes_filter(self, coin: CoinData) -> bool:
        f = self.filter_var.get()
        if f == "ALL":
            return True
        if f == "ERROR":
            return coin.error is not None
        if f == "EXIT":
            return (str(coin.signal_now).startswith("EXIT") or str(coin.last_event).startswith("EXIT"))
        if f in ("LONG", "SHORT"):
            return (coin.signal_now == f or coin.last_event == f or coin.position == f)
        return True

    def _passes_search(self, coin: CoinData) -> bool:
        q = self.search_var.get().strip().lower()
        if not q:
            return True
        return (q in coin.ticker.lower()) or (q in coin.name.lower())

    def _update_tree(self):
        self.tree.delete(*self.tree.get_children())

        for c in self.coins.values():
            if not self._passes_filter(c) or not self._passes_search(c):
                continue

            signal_now = "ERROR" if c.error else c.signal_now

            if c.error:
                tag = "error"
            elif c.position == "LONG":
                tag = "long"
            elif c.position == "SHORT":
                tag = "short"
            elif str(c.last_event).startswith("EXIT") or str(signal_now).startswith("EXIT"):
                tag = "exit"
            else:
                tag = "neutral"

            price_str = self._format_price(c.ticker, float(c.price or 0.0))
            change_str = "—" if c.change_24h is None else f"{float(c.change_24h):+.2f}%"
            vol_str = self._format_volume(float(c.volume_24h or 0.0))

            rsi60_str = f"{c.rsi60:.1f}" if not np.isnan(c.rsi60) else "—"
            rsi240_str = f"{c.rsi240:.1f}" if not np.isnan(c.rsi240) else "—"
            # Show profile effect: base → effective (Long threshold). Short threshold shown as-is.
            if (not np.isnan(getattr(c, "baseLongThr60", np.nan))) and (not np.isnan(c.longThr60)) and (abs(float(getattr(c, "profile_off60", 0.0))) > 0.0001):
                thr60_str = f"{c.baseLongThr60:.1f}→{c.longThr60:.1f}/{c.shortThr60:.1f}"
            else:
                thr60_str = f"{c.longThr60:.1f}/{c.shortThr60:.1f}" if (not np.isnan(c.longThr60) and not np.isnan(c.shortThr60)) else "—"

            if (not np.isnan(getattr(c, "baseLongThr240", np.nan))) and (not np.isnan(c.longThr240)) and (abs(float(getattr(c, "profile_off240", 0.0))) > 0.0001):
                thr240_str = f"{c.baseLongThr240:.1f}→{c.longThr240:.1f}/{c.shortThr240:.1f}"
            else:
                thr240_str = f"{c.longThr240:.1f}/{c.shortThr240:.1f}" if (not np.isnan(c.longThr240) and not np.isnan(c.shortThr240)) else "—"
            sl_str = f"{c.sl_price:,.4f}" if (c.position != "NONE" and not np.isnan(c.sl_price)) else "—"
            tp_str = f"{c.tp_price:,.4f}" if (c.position != "NONE" and not np.isnan(c.tp_price)) else "—"

            vals = (
                f"{c.ticker} {c.name}",
                price_str, change_str, vol_str,
                rsi60_str, rsi240_str,
                thr60_str, thr240_str,
                c.position, sl_str, tp_str,
                signal_now, str(c.last_event),
            )
            self.tree.insert("", "end", values=vals, tags=(tag,))

        # Auto-select first row so chart is never blank
        try:
            if (not self.selected_ticker) or (self.selected_ticker not in self.coins):
                kids = self.tree.get_children()
                if kids:
                    self.tree.selection_set(kids[0])
                    self.tree.focus(kids[0])
                    values = self.tree.item(kids[0])["values"]
                    if values:
                        ticker = str(values[0]).split()[0]
                        if ticker in self.coins:
                            self.selected_ticker = ticker
                            self._update_chart()
                            self._update_dashboard_selected()
        except Exception:
            pass

    def _on_select(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        values = self.tree.item(sel[0])["values"]
        if not values:
            return
        ticker = str(values[0]).split()[0]
        if ticker in self.coins:
            self.selected_ticker = ticker
            self._update_chart()
            self._update_dashboard_selected()

    def _update_dashboard_selected(self):
        if not self.selected_ticker or self.selected_ticker not in self.coins:
            return
        c = self.coins[self.selected_ticker]
        self.db_coin.set(f"{c.ticker} {c.name}")
        self.db_price.set(self._format_price(c.ticker, float(c.price or 0.0)))
        self.db_change.set("24h: —" if not c.change_24h else f"24h: {float(c.change_24h):+.2f}%")
        self.db_volume.set(f"Vol 24h: {self._format_volume(float(c.volume_24h or 0.0))}")
        self.db_position.set(f"Position: {c.position}")
        self.db_signal_now.set(f"Signal: {'ERROR' if c.error else c.signal_now}")
        self.db_last_event.set(f"Last: {c.last_event}")
        self.db_last_age.set("—" if not c.last_event_time else f"Age: {int((datetime.now() - c.last_event_time).total_seconds())}s")
        self.db_sl.set(f"SL: {(f'{c.sl_price:,.4f}' if (c.position != 'NONE' and not np.isnan(c.sl_price)) else '—')}")
        self.db_tp.set(f"TP: {(f'{c.tp_price:,.4f}' if (c.position != 'NONE' and not np.isnan(c.tp_price)) else '—')}")
        self.db_rsi.set(
            f"RSI60/240: "
            f"{(f'{c.rsi60:.1f}' if not np.isnan(c.rsi60) else '—')} / "
            f"{(f'{c.rsi240:.1f}' if not np.isnan(c.rsi240) else '—')}"
        )
        # Threshold display (with optional profile offsets: base→effective)
        base60 = getattr(c, "baseLongThr60", np.nan)
        base240 = getattr(c, "baseLongThr240", np.nan)
        off60 = float(getattr(c, "profile_off60", 0.0) or 0.0)
        off240 = float(getattr(c, "profile_off240", 0.0) or 0.0)

        if (not np.isnan(base60)) and (not np.isnan(c.longThr60)) and abs(off60) > 0.0001:
            thr60_txt = f"{base60:.1f}→{c.longThr60:.1f}/{c.shortThr60:.1f}"
        else:
            thr60_txt = f"{c.longThr60:.1f}/{c.shortThr60:.1f}" if (not np.isnan(c.longThr60) and not np.isnan(c.shortThr60)) else "—"

        if (not np.isnan(base240)) and (not np.isnan(c.longThr240)) and abs(off240) > 0.0001:
            thr240_txt = f"{base240:.1f}→{c.longThr240:.1f}/{c.shortThr240:.1f}"
        else:
            thr240_txt = f"{c.longThr240:.1f}/{c.shortThr240:.1f}" if (not np.isnan(c.longThr240) and not np.isnan(c.shortThr240)) else "—"

        self.db_thr.set(
            f"Profil: {getattr(c, 'profile_name', '—')} | "
            f"Thr60|240: {thr60_txt} | {thr240_txt}"
        )

        # WHY panel (transparent decision making)
        try:
            if hasattr(self, "why_text") and self.why_text is not None:
                lines = getattr(c, "why_lines", None)
                if not lines:
                    txt = "(keine WHY-Daten verfügbar – bitte kurz warten / Daten laden)"
                else:
                    txt = "\n".join([str(x) for x in lines])
                self.why_text.configure(state="normal")
                self.why_text.delete("1.0", tk.END)
                self.why_text.insert("1.0", txt)
                self.why_text.configure(state="disabled")
        except Exception:
            pass

    def _update_chart(self):
        if not self.selected_ticker or self.selected_ticker not in self.coins:
            return
        self.chart.update(self.coins[self.selected_ticker], self.config)

    # ---------------- feed/export ----------------
    def _push_feed(self, line: str):
        def ui():
            self.events_list.insert(tk.END, line)
            self.events_list.yview_moveto(1.0)
        self.root.after(0, ui)

    def _clear_events(self):
        self.events_list.delete(0, tk.END)

    
    # ---------------------- Phase 1.3: Monitoring & Alerts ----------------------
    def _set_alert(self, level: str, message: str = "") -> None:
        level = (level or "OK").upper().strip()
        if level not in ("OK", "WARN", "FAIL"):
            level = "WARN"
        msg = (message or "").strip()
        self._last_alert_level = level
        if level == "OK":
            self.alert_var.set("Alerts: OK")
            try:
                self._alert_label.config(fg=THEME["GREEN"])
            except Exception:
                pass
        elif level == "WARN":
            self.alert_var.set(f"Alerts: WARN {msg}".strip())
            try:
                self._alert_label.config(fg=THEME["YELLOW"])
            except Exception:
                pass
        else:
            self.alert_var.set(f"Alerts: FAIL {msg}".strip())
            try:
                self._alert_label.config(fg=THEME["RED"])
            except Exception:
                pass

    def _refresh_audit_tail(self) -> None:
        """Refresh audit tab with last 50 router audit entries."""
        try:
            entries = self.signal_router.tail_audit(50)
        except Exception:
            entries = []
        try:
            self.audit_list.delete(0, tk.END)
            for e in entries:
                if isinstance(e, dict):
                    sid = e.get("signal_id") or e.get("id") or ""
                    sym = e.get("symbol") or ""
                    ev = e.get("event") or ""
                    ts = e.get("handled_at_utc") or e.get("time_utc") or ""
                    dec = ""
                    if e.get("skipped_reason"):
                        dec = f"SKIP:{e.get('skipped_reason')}"
                    elif e.get("sent"):
                        dec = "SENT_OK" if e.get("send_ok") else "SENT_FAIL"
                    elif e.get("logged"):
                        dec = "LOGGED"
                    line = f"{ts} {sym} {ev} {dec} id={sid}".strip()
                else:
                    line = str(e)
                self.audit_list.insert(tk.END, line)
            # Autoscroll to end
            if entries:
                self.audit_list.yview_moveto(1.0)
        except Exception:
            pass

    def _export_audit(self) -> None:
        """Export the raw router audit jsonl file."""
        src = os.path.join(USER_DATA, "signal_audit.jsonl")
        if not os.path.exists(src):
            messagebox.showwarning("Export", "Keine Audit-Datei gefunden (signal_audit.jsonl).")
            return
        path = filedialog.asksaveasfilename(defaultextension=".jsonl", filetypes=[("JSONL", "*.jsonl"), ("All", "*.*")], title="Audit exportieren")
        if not path:
            return
        try:
            with open(src, "rb") as fsrc, open(path, "wb") as fdst:
                fdst.write(fsrc.read())
            messagebox.showinfo("Export", f"Audit exportiert:\n{path}")
        except Exception as e:
            messagebox.showerror("Export", f"Export fehlgeschlagen: {e}")

    def _export_support_bundle(self) -> None:
        """Export a ZIP bundle for support: config + journal + router state + audit + gui.log."""
        path = filedialog.asksaveasfilename(defaultextension=".zip", filetypes=[("ZIP", "*.zip")], title="Support-Bundle exportieren")
        if not path:
            return
        try:
            import zipfile
            files = []
            # Config
            cfg_path = os.path.join(ROOT, "cryptovision_temto_config.json")
            if os.path.exists(cfg_path):
                files.append((cfg_path, "cryptovision_temto_config.json"))
            # Journal
            journal_path = str(self.config.get("journal_file") or os.path.join(USER_DATA, "journal.csv"))
            if os.path.exists(journal_path):
                files.append((journal_path, "journal.csv"))
            # Router state + audit
            st = os.path.join(USER_DATA, "signal_router_state.json")
            if os.path.exists(st):
                files.append((st, "signal_router_state.json"))
            aud = os.path.join(USER_DATA, "signal_audit.jsonl")
            if os.path.exists(aud):
                files.append((aud, "signal_audit.jsonl"))
            # GUI log
            gl = os.path.join(ROOT, "gui.log")
            if os.path.exists(gl):
                files.append((gl, "gui.log"))

            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
                for src, arc in files:
                    try:
                        z.write(src, arcname=arc)
                    except Exception:
                        pass
            messagebox.showinfo("Export", f"Support-Bundle erstellt:\n{path}")
        except Exception as e:
            messagebox.showerror("Export", f"Bundle Export fehlgeschlagen: {e}")

    def _schedule_audit_refresh(self) -> None:
        try:
            self._refresh_audit_tail()
        except Exception:
            pass
        try:
            self.root.after(5000, self._schedule_audit_refresh)  # every 5 seconds
        except Exception:
            pass

    def _export_events(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")], title="Events exportieren")
        if not path:
            return
        try:
            lines = self.events_list.get(0, tk.END)
            with open(path, "w", encoding="utf-8") as f:
                f.write("line\n")
                for ln in lines:
                    f.write("\"%s\"\n" % (str(ln).replace('"', '""'),))
            messagebox.showinfo("Export", f"Export OK:\n{path}")
        except Exception as e:
            messagebox.showerror("Export Fehler", str(e))

    # ---------------- controls ----------------
    def _toggle_pause(self):
        self.paused = not self.paused
        self.pause_btn.config(text="Weiter" if self.paused else "Pause")
        self.status_var.set("PAUSE" if self.paused else "LÄUFT...")

    def _on_close(self):
        self.running = False
        try:
            self.streamer.stop()
        except Exception:
            pass
        self._save_config()
        self.root.destroy()

    # ---------------- run ----------------
    def run(self):
        self.root.mainloop()


def main() -> None:
    # Preflight: logging + selftest (imports)
    setup_logging(os.path.join(ROOT, 'gui.log'), also_console=True)
    ok, errors = run_selftest()
    log_selftest_result(ok, errors)
    if not ok:
        try:
            import tkinter.messagebox as _mb
            _mb.showerror('TEMTO Selftest FAILED', 'Selftest failed. See gui.log for details.')
        except Exception:
            pass
        return

    app = CryptoVisionApp()
    app.run()


if __name__ == "__main__":
    main()