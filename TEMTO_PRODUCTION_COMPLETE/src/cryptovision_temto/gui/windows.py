# -*- coding: utf-8 -*-
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import os
import glob
from datetime import datetime

import pandas as pd

from cryptovision_temto.gui.theme import THEME, apply_ttk_theme, apply_canvas_theme


class PionexFuturesWindow(tk.Toplevel):
    def __init__(self, master, cfg: dict, on_save_callback, on_after_save=None):
        super().__init__(master)
        self.title("Pionex Futures – Signal Listener")
        self.geometry("1120x640")
        self.minsize(980, 520)

        self.cfg = cfg
        self.on_save_callback = on_save_callback
        self.on_after_save = on_after_save

        self.cfg.setdefault("pionex_futures", {})
        self.cfg.setdefault("pionex_futures_bots", {})
        self.cfg.setdefault("coins", {})

        pf = self.cfg.get("pionex_futures", {}) or {}
        self.var_enabled = tk.BooleanVar(value=bool(pf.get("enabled", False)))
        self.var_cd = tk.IntVar(value=int(pf.get("cooldown_seconds", 12)))

        apply_ttk_theme(self, THEME)

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Pionex Futures Signal Listener (Webhook)", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 8))

        top = ttk.Frame(frm)
        top.pack(fill="x", pady=(0, 10))
        ttk.Checkbutton(top, text="Senden aktiviert", variable=self.var_enabled).pack(side="left")
        ttk.Label(top, text="Cooldown (Sek):").pack(side="left", padx=(16, 6))
        ttk.Entry(top, textvariable=self.var_cd, width=8).pack(side="left")

        ttk.Separator(frm).pack(fill="x", pady=10)

        canvas = tk.Canvas(frm, highlightthickness=0)
        apply_canvas_theme(canvas, THEME)
        scroll_y = ttk.Scrollbar(frm, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll_y.set)

        canvas.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        hdr = ttk.Frame(inner)
        hdr.pack(fill="x", pady=(0, 6))
        ttk.Label(hdr, text="Coin", width=10).pack(side="left")
        ttk.Label(hdr, text="Show", width=7).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="Bot", width=6).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="Webhook URL (token=...)", width=72).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="signal_type UUID", width=40).pack(side="left", padx=(6, 0))

        self.rows = {}

        tickers = list((self.cfg.get("coins", {}) or {}).keys())
        tickers.sort()

        for t in tickers:
            coin_cfg = self.cfg["coins"].get(t, {}) or {}
            bot_cfg = self.cfg["pionex_futures_bots"].get(t, {}) or {}

            r = ttk.Frame(inner)
            r.pack(fill="x", pady=2)

            ttk.Label(r, text=t, width=10).pack(side="left")

            var_show = tk.BooleanVar(value=bool(coin_cfg.get("enabled", False)))
            ttk.Checkbutton(r, variable=var_show).pack(side="left", padx=(8, 0))

            var_bot = tk.BooleanVar(value=bool(bot_cfg.get("enabled", False)))
            ttk.Checkbutton(r, variable=var_bot).pack(side="left", padx=(18, 0))

            var_url = tk.StringVar(value=str(bot_cfg.get("url", "")))
            ttk.Entry(r, textvariable=var_url, width=82).pack(side="left", padx=(10, 0))

            var_st = tk.StringVar(value=str(bot_cfg.get("signal_type", "")))
            ttk.Entry(r, textvariable=var_st, width=44).pack(side="left", padx=(10, 0))

            self.rows[t] = {"show": var_show, "bot": var_bot, "url": var_url, "st": var_st}

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(12, 0))
        ttk.Button(btns, text="Speichern", command=self._save).pack(side="right")
        ttk.Button(btns, text="Schließen", command=self.destroy).pack(side="right", padx=8)

    def _save(self) -> None:
        self.cfg.setdefault("pionex_futures", {})
        self.cfg["pionex_futures"]["enabled"] = bool(self.var_enabled.get())
        self.cfg["pionex_futures"]["cooldown_seconds"] = int(self.var_cd.get())

        self.cfg.setdefault("pionex_futures_bots", {})
        self.cfg.setdefault("coins", {})

        for t, r in self.rows.items():
            self.cfg["coins"].setdefault(t, {"name": t, "enabled": False})
            self.cfg["coins"][t]["enabled"] = bool(r["show"].get())

            self.cfg["pionex_futures_bots"][t] = {
                "enabled": bool(r["bot"].get()),
                "url": str(r["url"].get()).strip(),
                "signal_type": str(r["st"].get()).strip(),
            }

        self.on_save_callback()
        if self.on_after_save:
            self.on_after_save()

        messagebox.showinfo("Gespeichert", "Pionex Futures Einstellungen gespeichert.")


class CoinStrategyWindow(tk.Toplevel):
    def __init__(self, master, cfg: dict, on_save_callback, on_after_save=None):
        super().__init__(master)
        self.title("Coin Strategie – RSI pro Coin")
        self.geometry("980x620")
        self.minsize(900, 520)

        self.cfg = cfg
        self.on_save_callback = on_save_callback
        self.on_after_save = on_after_save

        self.cfg.setdefault("coin_overrides", {})
        self.cfg.setdefault("coins", {})

        apply_ttk_theme(self, THEME)

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Coin Strategie (Pro Coin RSI + Basen)", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 6))

        # Preset selector (fills the table; values remain editable)
        presets_bar = ttk.Frame(frm)
        presets_bar.pack(fill="x", pady=(0, 8))
        ttk.Label(presets_bar, text="Preset:").pack(side="left")
        self.var_preset = tk.StringVar(value="Manuell")
        preset_box = ttk.Combobox(
            presets_bar,
            textvariable=self.var_preset,
            values=["Manuell", "Aggressiv", "Normal", "Konservativ", "OPTIMIZED 2026"],
            width=14,
            state="readonly",
        )
        preset_box.pack(side="left", padx=(6, 8))
        ttk.Button(presets_bar, text="Anwenden", command=self._apply_preset).pack(side="left")
        ttk.Label(presets_bar, text="(Presets werden über TEMTO Trading Console / Profil gesteuert)", foreground="#9aa0a6").pack(side="left", padx=10)
        ttk.Label(frm, text="Es werden nur Coins angezeigt, die aktiviert sind (enabled=true).", foreground=THEME["MUTED"]).pack(anchor="w", pady=(0, 10))

        canvas = tk.Canvas(frm, highlightthickness=0)
        apply_canvas_theme(canvas, THEME)
        scroll_y = ttk.Scrollbar(frm, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll_y.set)

        canvas.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        hdr = ttk.Frame(inner)
        hdr.pack(fill="x", pady=(0, 6))
        ttk.Label(hdr, text="Coin", width=10).pack(side="left")
        ttk.Label(hdr, text="RSI Len", width=8).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="bLong60", width=9).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="bShort60", width=9).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="bLong240", width=10).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="bShort240", width=10).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="SL%", width=7).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="TP%", width=7).pack(side="left", padx=(6, 0))

        self.rows = {}

        tickers = [t for t, v in (self.cfg.get("coins", {}) or {}).items() if bool((v or {}).get("enabled", False))]
        tickers.sort()

        for t in tickers:
            ov = (self.cfg.get("coin_overrides", {}) or {}).get(t, {}) or {}

            r = ttk.Frame(inner)
            r.pack(fill="x", pady=2)
            ttk.Label(r, text=t, width=10).pack(side="left")

            var_rsi = tk.IntVar(value=int(ov.get("rsi_len", self.cfg.get("rsi_len", 14))))
            ttk.Entry(r, textvariable=var_rsi, width=8).pack(side="left", padx=(6, 0))

            var_bl60 = tk.DoubleVar(value=float(ov.get("baseLong60", 40.0)))
            ttk.Entry(r, textvariable=var_bl60, width=9).pack(side="left", padx=(6, 0))

            var_bs60 = tk.DoubleVar(value=float(ov.get("baseShort60", 72.0)))
            ttk.Entry(r, textvariable=var_bs60, width=9).pack(side="left", padx=(6, 0))

            var_bl240 = tk.DoubleVar(value=float(ov.get("baseLong240", 37.0)))
            ttk.Entry(r, textvariable=var_bl240, width=10).pack(side="left", padx=(6, 0))

            var_bs240 = tk.DoubleVar(value=float(ov.get("baseShort240", 67.0)))
            ttk.Entry(r, textvariable=var_bs240, width=10).pack(side="left", padx=(6, 0))

            var_sl = tk.DoubleVar(value=float(ov.get("sl", 3.35)))
            ttk.Entry(r, textvariable=var_sl, width=7).pack(side="left", padx=(6, 0))

            var_tp = tk.DoubleVar(value=float(ov.get("tp", 8.25)))
            ttk.Entry(r, textvariable=var_tp, width=7).pack(side="left", padx=(6, 0))

            self.rows[t] = {
                "rsi_len": var_rsi,
                "baseLong60": var_bl60,
                "baseShort60": var_bs60,
                "baseLong240": var_bl240,
                "baseShort240": var_bs240,
                "sl": var_sl,
                "tp": var_tp,
            }

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(12, 0))
        ttk.Button(btns, text="Speichern", command=self._save).pack(side="right")
        ttk.Button(btns, text="Schließen", command=self.destroy).pack(side="right", padx=8)

    def _save(self):
        for t, v in self.rows.items():
            rsi_len = int(v["rsi_len"].get())
            if rsi_len < 2 or rsi_len > 100:
                messagebox.showerror("Fehler", f"{t}: RSI Len muss zwischen 2 und 100 liegen.")
                return

        self.cfg.setdefault("coin_overrides", {})
        for t, v in self.rows.items():
            self.cfg["coin_overrides"][t] = {
                "rsi_len": int(v["rsi_len"].get()),
                "baseLong60": float(v["baseLong60"].get()),
                "baseShort60": float(v["baseShort60"].get()),
                "baseLong240": float(v["baseLong240"].get()),
                "baseShort240": float(v["baseShort240"].get()),
                "sl": float(v["sl"].get()),
                "tp": float(v["tp"].get()),
            }

        self.on_save_callback()
        if self.on_after_save:
            self.on_after_save()

        messagebox.showinfo("Gespeichert", "Coin Strategie gespeichert.")

class BacktestDashboardWindow(tk.Toplevel):
    """
    Backtest Dashboard (Tkinter)

    Two modes:
      1) Browse existing runs in backtest_results/backtest_*
      2) Run a new backtest directly from the dashboard:
         - select coins
         - set days
         - set investment (USDT)
         - compute PnL in USDT (equal weight across selected coins)

    Notes:
      - Uses the existing backtester (cryptovision_temto.backtest.runner.run_backtest)
      - LONG-only / Spot parity: allow_shorts is forced False
    """
    def __init__(self, master, theme: dict, default_results_dir: str = "backtest_results", cfg: dict | None = None):
        super().__init__(master)
        # Ensure this window also follows the global Temto branding
        apply_ttk_theme(self, theme or THEME)
        self.cfg = cfg or {}
        self.title("Backtest Dashboard")
        self.geometry("1450x820")
        self.minsize(1200, 700)

        self.theme = theme
        self.results_dir = tk.StringVar(value=default_results_dir)
        self.selected_run = tk.StringVar(value="")
        self.selected_coin = tk.StringVar(value="")

        # Run controls
        self.days_var = tk.IntVar(value=30)
        self.invest_usdt_var = tk.DoubleVar(value=1000.0)
        self.leverage_var = tk.DoubleVar(value=float((self.cfg or {}).get("leverage", 1.0)))
        self.alloc_mode_var = tk.StringVar(value="EQUAL_WEIGHT")

        self._summary_df: pd.DataFrame | None = None
        self._trades_df: pd.DataFrame | None = None
        self._cfg = cfg  # may be None, will lazy-load

        # Layout
        outer = ttk.Frame(self, padding=10)
        outer.pack(fill="both", expand=True)

        # ---- Top controls: run backtest + browse runs ----
        top = ttk.Frame(outer)
        top.pack(fill="x", pady=(0, 8))

        # Left: run inputs
        run_box = ttk.LabelFrame(top, text="Run Backtest", padding=8)
        run_box.pack(side="left", fill="x", expand=True)

        ttk.Label(run_box, text="Days:").grid(row=0, column=0, sticky="w")
        # NOTE: ttk.Spinbox on Windows often keeps a bright arrow-button area even
        # under a dark theme. Use tk.Spinbox so we can fully control colors.
        tk.Spinbox(
            run_box,
            from_=1,
            to=3650,
            textvariable=self.days_var,
            width=6,
            bg=theme.get("PANEL_BG", "#0F1623"),
            fg=theme.get("TEXT", "#EAF2FF"),
            insertbackground=theme.get("TEXT", "#EAF2FF"),
            buttonbackground=theme.get("PANEL_BG_2", "#121C2C"),
            relief="flat",
            highlightthickness=1,
            highlightbackground=theme.get("BORDER", "#233044"),
            highlightcolor=theme.get("BLUE", "#58A6FF"),
        ).grid(row=0, column=1, sticky="w", padx=(6, 14))

        ttk.Label(run_box, text="Investment (USDT):").grid(row=0, column=2, sticky="w")
        ttk.Entry(run_box, textvariable=self.invest_usdt_var, width=10).grid(row=0, column=3, sticky="w", padx=(6, 14))

        ttk.Label(run_box, text="Leverage:").grid(row=0, column=4, sticky="w")
        ttk.Entry(run_box, textvariable=self.leverage_var, width=6).grid(row=0, column=5, sticky="w", padx=(6, 14))

        ttk.Label(run_box, text="Allocation:").grid(row=0, column=6, sticky="w")
        ttk.Combobox(run_box, textvariable=self.alloc_mode_var, values=["EQUAL_WEIGHT"], state="readonly", width=14)\
            .grid(row=0, column=5, sticky="w", padx=(6, 14))

        self.btn_run = ttk.Button(run_box, text="Run Backtest", style="Temto.Primary.TButton", command=self._run_backtest_clicked)
        self.btn_run.grid(row=0, column=6, sticky="w")

        self.run_status = tk.StringVar(value="—")
        ttk.Label(run_box, textvariable=self.run_status).grid(row=0, column=7, sticky="w", padx=(14, 0))

        # Coin selection (multi-select listbox)
        ttk.Label(run_box, text="Coins (multi-select):").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.coin_list = tk.Listbox(run_box, selectmode="extended", height=5, exportselection=False, bg="#0F1623", fg="#c9d1d9", selectbackground="#3975C0", selectforeground="#EAF2FF", highlightthickness=0, relief="flat", borderwidth=0)
        self.coin_list.grid(row=1, column=1, columnspan=7, sticky="we", pady=(8, 0))
        run_box.grid_columnconfigure(7, weight=1)

        # Right: results dir / refresh
        browse_box = ttk.LabelFrame(top, text="Results", padding=8)
        browse_box.pack(side="right", fill="x")
        ttk.Label(browse_box, text="Results Dir:").grid(row=0, column=0, sticky="w")
        ttk.Entry(browse_box, textvariable=self.results_dir, width=46).grid(row=0, column=1, sticky="w", padx=(8, 6))
        ttk.Button(browse_box, text="Browse", command=self._browse_results_dir).grid(row=0, column=2, sticky="w", padx=(0, 8))
        ttk.Button(browse_box, text="Refresh", command=self._refresh_runs).grid(row=0, column=3, sticky="w")

        # ---- Middle paned: runs list vs tables ----
        mid = ttk.Panedwindow(outer, orient="horizontal")
        mid.pack(fill="both", expand=True)

        # Left: runs list
        left = ttk.Frame(mid, padding=(0, 0, 8, 0))
        mid.add(left, weight=1)

        ttk.Label(left, text="Backtest Runs", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.runs_list = tk.Listbox(left, height=18, exportselection=False, bg="#0F1623", fg="#c9d1d9", selectbackground="#3975C0", selectforeground="#EAF2FF", highlightthickness=0, relief="flat", borderwidth=0)
        self.runs_list.pack(fill="both", expand=True, pady=(6, 0))
        self.runs_list.bind("<<ListboxSelect>>", lambda e: self._on_run_select())

        # Right: summary + trades + chart
        right = ttk.Frame(mid)
        mid.add(right, weight=4)

        # Summary
        ttk.Label(right, text="Summary", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.summary_tree = ttk.Treeview(
            right,
            columns=("coin","n_trades","win_rate_pct","total_return_pct","max_drawdown_pct","pnl_usdt"),
            show="headings",
            height=8
        )
        col_defs = [
            ("coin",120), ("n_trades",80), ("win_rate_pct",90),
            ("total_return_pct",120), ("max_drawdown_pct",120), ("pnl_usdt",110)
        ]
        for col, w in col_defs:
            self.summary_tree.heading(col, text=col)
            self.summary_tree.column(col, width=w, anchor="center")
        self.summary_tree.pack(fill="x", pady=(6, 8))
        self.summary_tree.bind("<<TreeviewSelect>>", lambda e: self._on_coin_select())

        # Portfolio result line
        self.portfolio_line = tk.StringVar(value="Portfolio: —")
        ttk.Label(right, textvariable=self.portfolio_line, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 8))

        lower = ttk.Panedwindow(right, orient="horizontal")
        lower.pack(fill="both", expand=True)

        # Trades table
        trades_frame = ttk.Frame(lower)
        lower.add(trades_frame, weight=3)
        ttk.Label(trades_frame, text="Trades", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.trades_tree = ttk.Treeview(
            trades_frame,
            columns=("side","entry_time","exit_time","entry_price","exit_price","pnl_pct","reason"),
            show="headings",
            height=14
        )
        cols = [
            ("side",70), ("entry_time",170), ("exit_time",170),
            ("entry_price",110), ("exit_price",110), ("pnl_pct",80), ("reason",70)
        ]
        for col, w in cols:
            self.trades_tree.heading(col, text=col)
            self.trades_tree.column(col, width=w, anchor="center")
        self.trades_tree.pack(fill="both", expand=True, pady=(6, 0))

        # Equity chart
        chart_frame = ttk.Frame(lower, padding=(10, 0, 0, 0))
        lower.add(chart_frame, weight=2)
        ttk.Label(chart_frame, text="Equity", font=("Segoe UI", 11, "bold")).pack(anchor="w")

        from matplotlib.figure import Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

        self.fig = Figure(figsize=(5, 3), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, pady=(6, 0))

        # Init
        self._load_coin_list_from_config()
        self._refresh_runs()

    # ---------- coin list ----------
    def _load_coin_list_from_config(self) -> None:
        """
        Populate the multi-select coin list.
        Uses config coins if available; otherwise falls back to coins seen in existing runs.
        """
        self.coin_list.delete(0, tk.END)

        cfg = self._get_cfg_safe()
        coins = []
        if cfg:
            for sym, meta in (cfg.get("coins", {}) or {}).items():
                if bool((meta or {}).get("enabled", False)):
                    coins.append(sym)
        coins = sorted(set(coins))

        # fallback: scan runs for trades_*.csv
        if not coins:
            base = self._abs_results_dir()
            if base and os.path.isdir(base):
                for run in os.listdir(base):
                    run_dir = os.path.join(base, run)
                    if not (os.path.isdir(run_dir) and run.startswith("backtest_")):
                        continue
                    for fp in glob.glob(os.path.join(run_dir, "trades_*.csv")):
                        sym = os.path.basename(fp).replace("trades_", "").replace(".csv", "")
                        coins.append(sym)
            coins = sorted(set(coins))

        for sym in coins:
            self.coin_list.insert(tk.END, sym)

        # preselect all (practical default)
        if coins:
            self.coin_list.selection_set(0, tk.END)

    def _get_selected_coins(self) -> list[str]:
        idx = list(self.coin_list.curselection())
        if not idx:
            return []
        return [self.coin_list.get(i) for i in idx]

    # ---------- run backtest ----------
    def _run_backtest_clicked(self):
        coins = self._get_selected_coins()
        if not coins:
            messagebox.showwarning("Backtest", "Please select at least one coin.")
            return
        try:
            days = int(self.days_var.get())
            if days <= 0:
                raise ValueError
        except Exception:
            messagebox.showwarning("Backtest", "Days must be a positive integer.")
            return
        try:
            invest = float(self.invest_usdt_var.get())
            if invest <= 0:
                raise ValueError
        except Exception:
            messagebox.showwarning("Backtest", "Investment must be a positive number (USDT).")
            return

        self.btn_run.config(state="disabled")
        self.run_status.set("Running…")
        self.portfolio_line.set("Portfolio: —")

        def job():
            try:
                cfg = self._get_cfg_safe()
                if cfg is None:
                    raise RuntimeError("Config not available")

                # Import here to keep GUI import graph simple
                from cryptovision_temto.backtest.runner import run_backtest

                out_dir = self.results_dir.get().strip() or "backtest_results"
                # Force LONG-only for Spot parity
                out_path = run_backtest(cfg, days=days, coins=coins, out_dir=out_dir, allow_shorts=False, leverage=float(self.leverage_var.get() or 1.0))

                # Update UI in main thread
                def ui_done():
                    # results_dir should point to the parent folder containing backtest_*
                    parent = os.path.abspath(out_dir) if not os.path.isabs(out_dir) else out_dir
                    self.results_dir.set(parent)
                    self._refresh_runs(select_run=os.path.basename(out_path))
                    self.run_status.set(f"Done: {os.path.basename(out_path)}")
                    self.btn_run.config(state="normal")
                self.after(0, ui_done)
            except Exception as e:
                def ui_err(err=e):
                    self.run_status.set("Error")
                    self.btn_run.config(state="normal")
                    messagebox.showerror("Backtest", f"Backtest failed:\n{err}")
                self.after(0, ui_err)

        import threading
        threading.Thread(target=job, daemon=True).start()

    # ---------- results browsing ----------
    def _browse_results_dir(self):
        p = filedialog.askdirectory(title="Select backtest_results directory")
        if p:
            self.results_dir.set(p)
            self._refresh_runs()

    def _abs_results_dir(self) -> str:
        base = self.results_dir.get().strip()
        if not base:
            return ""
        return os.path.abspath(base) if not os.path.isabs(base) else base

    def _refresh_runs(self, select_run: str | None = None):
        self.runs_list.delete(0, tk.END)
        base = self._abs_results_dir()
        if not base or not os.path.isdir(base):
            return

        runs = []
        for name in os.listdir(base):
            full = os.path.join(base, name)
            if os.path.isdir(full) and name.startswith("backtest_"):
                runs.append(name)
        runs.sort(reverse=True)  # newest first
        for r in runs:
            self.runs_list.insert(tk.END, r)

        if not runs:
            return

        # auto-select: prefer select_run if provided
        idx = 0
        if select_run and select_run in runs:
            idx = runs.index(select_run)
        self.runs_list.selection_clear(0, tk.END)
        self.runs_list.selection_set(idx)
        self._on_run_select()

    def _on_run_select(self):
        sel = self.runs_list.curselection()
        if not sel:
            return
        run_name = self.runs_list.get(sel[0])
        self.selected_run.set(run_name)
        self._load_summary()

    # ---------- data loading ----------
    def _clear_tree(self, tree: ttk.Treeview):
        for item in tree.get_children():
            tree.delete(item)

    def _load_summary(self):
        self._clear_tree(self.summary_tree)
        self._clear_tree(self.trades_tree)
        # Recreate axes to avoid twin-axis buildup
        self.fig.clear()
        self.ax = self.fig.add_subplot(111)
        self.canvas.draw()

        base = self._abs_results_dir()
        run_dir = os.path.join(base, self.selected_run.get())
        if not os.path.isdir(run_dir):
            return

        summary_path = os.path.join(run_dir, "summary.csv")
        if os.path.isfile(summary_path):
            df = pd.read_csv(summary_path)
        else:
            df = self._compute_summary_from_trades(run_dir)

        # normalize columns
        for required in ["coin","n_trades","win_rate_pct","total_return_pct","max_drawdown_pct"]:
            if required not in df.columns:
                if required == "coin" and "symbol" in df.columns:
                    df["coin"] = df["symbol"]

        # Compute PnL in USDT (based on current Investment input)
        invest_total = float(self.invest_usdt_var.get() or 0.0)
        sel_coins = self._get_selected_coins()
        n_sel = max(1, len(sel_coins))  # avoid div-by-zero
        per_coin_capital = invest_total / n_sel if self.alloc_mode_var.get() == "EQUAL_WEIGHT" else invest_total

        pnl_map = self._compute_pnl_usdt_map(run_dir, per_coin_capital)

        df = df.copy()
        df["pnl_usdt"] = df["coin"].map(lambda c: pnl_map.get(str(c), 0.0))

        self._summary_df = df.copy()

        # populate
        best_coin = None
        best_pnl = None
        total_pnl = 0.0

        for _, row in df.iterrows():
            coin = str(row.get("coin",""))
            pnl_usdt = float(row.get("pnl_usdt", 0.0) or 0.0)
            total_pnl += pnl_usdt
            if best_pnl is None or pnl_usdt > best_pnl:
                best_pnl = pnl_usdt
                best_coin = coin

            vals = (
                coin,
                str(row.get("n_trades","")),
                str(row.get("win_rate_pct","")),
                str(row.get("total_return_pct","")),
                str(row.get("max_drawdown_pct","")),
                f"{pnl_usdt:,.2f}",
            )
            self.summary_tree.insert("", tk.END, values=vals)

        invest_total = float(self.invest_usdt_var.get() or 0.0)
        self.portfolio_line.set(
            f"Portfolio (Investment={invest_total:,.2f} USDT, Allocation={self.alloc_mode_var.get()}): "
            f"Total PnL={total_pnl:,.2f} USDT"
            + (f" | Best={best_coin} ({best_pnl:,.2f} USDT)" if best_coin is not None else "")
        )

        # auto-select top row
        children = self.summary_tree.get_children()
        if children:
            self.summary_tree.selection_set(children[0])
            self._on_coin_select()

    def _compute_pnl_usdt_map(self, run_dir: str, capital_usdt: float) -> dict[str, float]:
        """
        Computes compounded PnL (USDT) per coin from trades_*.csv using pnl_pct.
        """
        out: dict[str, float] = {}
        files = sorted(glob.glob(os.path.join(run_dir, "trades_*.csv")))
        for fp in files:
            sym = os.path.basename(fp).replace("trades_", "").replace(".csv", "")
            try:
                df = pd.read_csv(fp)
                if df.empty or "pnl_pct" not in df.columns:
                    out[sym] = 0.0
                    continue
                equity = float(capital_usdt)
                for p in df["pnl_pct"].astype(float).tolist():
                    equity *= (1.0 + p/100.0)
                out[sym] = float(equity - capital_usdt)
            except Exception:
                out[sym] = 0.0
        return out

    def _compute_summary_from_trades(self, run_dir: str) -> pd.DataFrame:
        rows = []
        files = sorted(glob.glob(os.path.join(run_dir, "trades_*.csv")))
        for fp in files:
            sym = os.path.basename(fp).replace("trades_", "").replace(".csv", "")
            df = pd.read_csv(fp)
            if df.empty:
                rows.append(dict(coin=sym, n_trades=0, win_rate_pct=0.0, total_return_pct=0.0, max_drawdown_pct=0.0))
                continue
            pnl = df["pnl_pct"].astype(float)
            n = int(len(pnl))
            win_rate = float((pnl > 0).sum() / n * 100.0) if n else 0.0
            total_ret = float(pnl.sum())  # matches existing backtest behavior more closely
            # rough drawdown from equity curve (compounded)
            eq = [100.0]
            for p in pnl:
                eq.append(eq[-1] * (1.0 + p/100.0))
            peak = eq[0]
            maxdd = 0.0
            for v in eq:
                peak = max(peak, v)
                dd = (peak - v) / peak * 100.0 if peak else 0.0
                maxdd = max(maxdd, dd)
            rows.append(dict(
                coin=sym,
                n_trades=n,
                win_rate_pct=round(win_rate, 2),
                total_return_pct=round(total_ret, 2),
                max_drawdown_pct=round(maxdd, 2),
            ))
        out = pd.DataFrame(rows)
        if not out.empty:
            out = out.sort_values("total_return_pct", ascending=False).reset_index(drop=True)
        return out

    def _on_coin_select(self):
        sel = self.summary_tree.selection()
        if not sel:
            return
        vals = self.summary_tree.item(sel[0], "values")
        if not vals:
            return
        coin = vals[0]
        self.selected_coin.set(coin)
        self._load_trades(coin)

    def _load_trades(self, coin: str):
        self._clear_tree(self.trades_tree)
        # Recreate axes to avoid twin-axis buildup
        self.fig.clear()
        self.ax = self.fig.add_subplot(111)

        base = self._abs_results_dir()
        run_dir = os.path.join(base, self.selected_run.get())
        fp = os.path.join(run_dir, f"trades_{coin}.csv")
        if not os.path.isfile(fp):
            self.canvas.draw()
            return
        df = pd.read_csv(fp)
        self._trades_df = df.copy()

        def fmt_ms(x):
            try:
                return datetime.utcfromtimestamp(int(x)/1000).strftime("%Y-%m-%d %H:%M")
            except Exception:
                return str(x)

        for _, r in df.iterrows():
            self.trades_tree.insert("", tk.END, values=(
                r.get("side",""),
                fmt_ms(r.get("entry_time_ms","")),
                fmt_ms(r.get("exit_time_ms","")),
                f'{float(r.get("entry_price",0.0)):.8f}',
                f'{float(r.get("exit_price",0.0)):.8f}',
                f'{float(r.get("pnl_pct",0.0)):.4f}',
                r.get("reason",""),
            ))

        # equity curve (compounded per-trade) + drawdown (same plot via twin axis)
        pnl = df["pnl_pct"].astype(float).tolist() if "pnl_pct" in df.columns else []
        eq = [100.0]
        for p in pnl:
            eq.append(eq[-1] * (1.0 + p/100.0))

        # Drawdown series (percent)
        peak = eq[0] if eq else 100.0
        dd = []
        maxdd = 0.0
        for v in eq:
            peak = max(peak, v)
            cur = (peak - v) / peak * 100.0 if peak else 0.0
            dd.append(cur)
            maxdd = max(maxdd, cur)

        # Styling (dark, Temto-like)
        panel_bg = (self.theme or {}).get("PANEL_BG", "#0F1623")
        text_c = (self.theme or {}).get("TEXT", "#EAF2FF")
        grid_c = (self.theme or {}).get("GRID", "#22324A") if (self.theme or {}).get("GRID") else "#22324A"

        self.fig.set_facecolor(panel_bg)
        self.ax.set_facecolor(panel_bg)

        x = list(range(len(eq)))

        # Colors (TradingView-like + Temto accent)
        eq_c = (self.theme or {}).get("ACCENT", "#25C1F1")
        dd_c = (self.theme or {}).get("HIGHLIGHT", "#D062B2")

        eq_line, = self.ax.plot(x, eq, linewidth=1.8, color=eq_c, label="Equity")
        self.ax.set_title(f"{coin} Equity + Drawdown (start=100)", color=text_c)
        self.ax.set_xlabel("trade #", color=text_c)
        self.ax.set_ylabel("equity", color=eq_c)
        self.ax.tick_params(axis="x", colors=text_c)
        self.ax.tick_params(axis="y", colors=eq_c)
        self.ax.grid(alpha=0.25, color=grid_c)

        ax2 = self.ax.twinx()
        ax2.set_facecolor(panel_bg)
        dd_line, = ax2.plot(x, dd, linewidth=1.4, color=dd_c, label="Drawdown %")
        ax2.fill_between(x, dd, 0, color=dd_c, alpha=0.10)
        ax2.set_ylabel("drawdown %", color=dd_c)
        ax2.tick_params(axis="y", colors=dd_c)

        # Combined legend
        self.ax.legend(handles=[eq_line, dd_line], loc="upper left", frameon=False, labelcolor=text_c)
        # keep drawdown axis with sensible range
        ax2.set_ylim(0, max(5.0, maxdd * 1.2))

        self.canvas.draw()

    # ---------- config ----------
    def _get_cfg_safe(self) -> dict | None:
        if self._cfg is not None:
            return self._cfg
        try:
            from cryptovision_temto.core.config import load_config
            self._cfg = load_config()
            return self._cfg
        except Exception:
            return None


# =========================
# PATCH: Fixed window classes (2026-01-29)
# Reason: previous version had broken indentation and undefined variables (use_var/on_toggle_callback),
# which caused blank windows at runtime.
# =========================
import logging as _logging
_logger_windows = _logging.getLogger("cryptovision.gui.windows")

class PionexFuturesWindow(tk.Toplevel):
    def __init__(self, master, cfg: dict, on_save_callback, on_after_save=None):
        super().__init__(master)
        self.title("Pionex Futures – Signal Listener")
        # Fit to screen (avoid opening partly off-screen on smaller displays)
        try:
            sw = int(self.winfo_screenwidth())
            sh = int(self.winfo_screenheight())
            w = min(1240, int(sw * 0.92))
            h = min(820, int(sh * 0.88))
            x = max(0, (sw - w) // 2)
            y = max(0, (sh - h) // 2)
            self.geometry(f"{w}x{h}+{x}+{y}")
            self.minsize(min(980, w), min(520, h))
        except Exception:
            self.geometry("1120x640")
            self.minsize(980, 520)
        self.resizable(True, True)

        self.cfg = cfg
        self.on_save_callback = on_save_callback
        self.on_after_save = on_after_save

        self.cfg.setdefault("pionex_futures", {})
        self.cfg.setdefault("pionex_futures_bots", {})
        self.cfg.setdefault("coins", {})

        pf = self.cfg.get("pionex_futures", {}) or {}
        self.var_enabled = tk.BooleanVar(value=bool(pf.get("enabled", False)))
        self.var_cd = tk.IntVar(value=int(pf.get("cooldown_seconds", 12)))

        apply_ttk_theme(self, THEME)

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Pionex Futures Signal Listener (Webhook)", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 8))

        top = ttk.Frame(frm)
        top.pack(fill="x", pady=(0, 10))
        ttk.Checkbutton(top, text="Senden aktiviert", variable=self.var_enabled).pack(side="left")
        ttk.Label(top, text="Cooldown (Sek):").pack(side="left", padx=(16, 6))
        ttk.Entry(top, textvariable=self.var_cd, width=8).pack(side="left")

        ttk.Separator(frm).pack(fill="x", pady=10)

        canvas = tk.Canvas(frm, highlightthickness=0)
        apply_canvas_theme(canvas, THEME)
        scroll_y = ttk.Scrollbar(frm, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll_y.set)

        canvas.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        hdr = ttk.Frame(inner)
        hdr.pack(fill="x", pady=(0, 6))
        ttk.Label(hdr, text="Coin", width=10).pack(side="left")
        ttk.Label(hdr, text="Show", width=7).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="Bot", width=6).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="Webhook URL (token=...)", width=72).pack(side="left", padx=(6, 0))
        ttk.Label(hdr, text="signal_type UUID", width=40).pack(side="left", padx=(6, 0))

        self.rows = {}
        tickers = sorted(list((self.cfg.get("coins", {}) or {}).keys()))
        for t in tickers:
            coin_cfg = self.cfg["coins"].get(t, {}) or {}
            bot_cfg = self.cfg["pionex_futures_bots"].get(t, {}) or {}

            r = ttk.Frame(inner)
            r.pack(fill="x", pady=2)

            ttk.Label(r, text=t, width=10).pack(side="left")

            var_show = tk.BooleanVar(value=bool(coin_cfg.get("enabled", False)))
            ttk.Checkbutton(r, variable=var_show).pack(side="left", padx=(8, 0))

            var_bot = tk.BooleanVar(value=bool(bot_cfg.get("enabled", False)))
            ttk.Checkbutton(r, variable=var_bot).pack(side="left", padx=(18, 0))

            var_url = tk.StringVar(value=str(bot_cfg.get("url", "")))
            ttk.Entry(r, textvariable=var_url, width=82).pack(side="left", padx=(10, 0))

            var_st = tk.StringVar(value=str(bot_cfg.get("signal_type", "")))
            ttk.Entry(r, textvariable=var_st, width=44).pack(side="left", padx=(10, 0))

            self.rows[t] = {"show": var_show, "bot": var_bot, "url": var_url, "st": var_st}

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(12, 0))
        ttk.Button(btns, text="Speichern", command=self._save).pack(side="right")
        ttk.Button(btns, text="Schließen", command=self.destroy).pack(side="right", padx=8)

    def _save(self):
        try:
            self.cfg.setdefault("pionex_futures", {})
            self.cfg["pionex_futures"]["enabled"] = bool(self.var_enabled.get())
            self.cfg["pionex_futures"]["cooldown_seconds"] = int(self.var_cd.get())

            self.cfg.setdefault("pionex_futures_bots", {})
            self.cfg.setdefault("coins", {})

            for coin, vars_ in (self.rows or {}).items():
                # show flag = coin enabled (UI convenience)
                self.cfg["coins"].setdefault(coin, {})
                self.cfg["coins"][coin]["enabled"] = bool(vars_["show"].get())

                self.cfg["pionex_futures_bots"].setdefault(coin, {})
                self.cfg["pionex_futures_bots"][coin]["enabled"] = bool(vars_["bot"].get())
                self.cfg["pionex_futures_bots"][coin]["url"] = str(vars_["url"].get()).strip()
                self.cfg["pionex_futures_bots"][coin]["signal_type"] = str(vars_["st"].get()).strip()

            _logger_windows.info("PionexFuturesWindow saved (enabled=%s cd=%s)", self.cfg["pionex_futures"]["enabled"], self.cfg["pionex_futures"]["cooldown_seconds"])

            if callable(self.on_save_callback):
                self.on_save_callback()
            if callable(self.on_after_save):
                self.on_after_save()
            messagebox.showinfo("OK", "Gespeichert.")
        except Exception as e:
            _logger_windows.exception("PionexFuturesWindow save failed: %s", e)
            messagebox.showerror("Fehler", f"Speichern fehlgeschlagen:\n{e}")

class CoinStrategyWindow(tk.Toplevel):
    def __init__(self, master, cfg: dict, on_save_callback, on_after_save=None):
        super().__init__(master)
        self.title("Coin Strategie – RSI pro Coin")
        self.geometry("980x620")
        self.minsize(900, 520)

        self.cfg = cfg
        self.on_save_callback = on_save_callback
        self.on_after_save = on_after_save

        self.cfg.setdefault("coin_overrides", {})
        self.cfg.setdefault("coins", {})

        apply_ttk_theme(self, THEME)

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Coin Strategie (Pro Coin RSI + Basen)", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 6))

        presets_bar = ttk.Frame(frm)
        presets_bar.pack(fill="x", pady=(0, 8))
        ttk.Label(presets_bar, text="Preset:").pack(side="left")
        self.var_preset = tk.StringVar(value="Manuell")
        preset_box = ttk.Combobox(presets_bar, textvariable=self.var_preset, values=["Manuell", "Aggressiv", "Normal", "Konservativ", "OPTIMIZED 2026"], width=18, state="readonly")
        preset_box.pack(side="left", padx=(6, 10))
        ttk.Button(presets_bar, text="Anwenden", command=self._apply_preset).pack(side="left")

        ttk.Separator(frm).pack(fill="x", pady=10)

        canvas = tk.Canvas(frm, highlightthickness=0)
        apply_canvas_theme(canvas, THEME)
        scroll_y = ttk.Scrollbar(frm, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll_y.set)

        canvas.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        hdr = ttk.Frame(inner)
        hdr.pack(fill="x", pady=(0, 6))
        cols = [("Coin", 10), ("On", 5), ("RSI", 6), ("L60", 6), ("S60", 6), ("L240", 6), ("S240", 6), ("SL", 6), ("TP", 6)]
        for label, w in cols:
            ttk.Label(hdr, text=label, width=w).pack(side="left", padx=(0, 6))

        self.rows = {}
        for coin in sorted((self.cfg.get("coins", {}) or {}).keys()):
            ov = (self.cfg.get("coin_overrides", {}) or {}).get(coin, {}) or {}
            r = ttk.Frame(inner)
            r.pack(fill="x", pady=2)

            ttk.Label(r, text=coin, width=10).pack(side="left")

            var_on = tk.BooleanVar(value=bool(ov.get("enabled", False)))
            ttk.Checkbutton(r, variable=var_on).pack(side="left", padx=(0, 10))

            def fvar(key, default):
                try:
                    return tk.DoubleVar(value=float(ov.get(key, default)))
                except Exception:
                    return tk.DoubleVar(value=float(default))

            var_rsi = tk.IntVar(value=int(ov.get("rsi_len", 14)))
            ttk.Entry(r, textvariable=var_rsi, width=6).pack(side="left", padx=(0, 6))

            var_l60 = fvar("baseLong60", 40.5); ttk.Entry(r, textvariable=var_l60, width=6).pack(side="left", padx=(0, 6))
            var_s60 = fvar("baseShort60", 59.5); ttk.Entry(r, textvariable=var_s60, width=6).pack(side="left", padx=(0, 6))
            var_l240 = fvar("baseLong240", 40.5); ttk.Entry(r, textvariable=var_l240, width=6).pack(side="left", padx=(0, 6))
            var_s240 = fvar("baseShort240", 59.5); ttk.Entry(r, textvariable=var_s240, width=6).pack(side="left", padx=(0, 6))
            var_sl = fvar("sl_pct", 3.35) if "sl_pct" in ov else fvar("sl", 3.35)
            ttk.Entry(r, textvariable=var_sl, width=6).pack(side="left", padx=(0, 6))
            var_tp = fvar("tp_pct", 8.25) if "tp_pct" in ov else fvar("tp", 8.25)
            ttk.Entry(r, textvariable=var_tp, width=6).pack(side="left", padx=(0, 6))

            self.rows[coin] = {"enabled": var_on, "rsi_len": var_rsi, "baseLong60": var_l60, "baseShort60": var_s60,
                               "baseLong240": var_l240, "baseShort240": var_s240, "sl": var_sl, "tp": var_tp}

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(12, 0))
        ttk.Button(btns, text="Speichern", command=self._save).pack(side="right")
        ttk.Button(btns, text="Schließen", command=self.destroy).pack(side="right", padx=8)

    def _apply_preset(self):
        name = self.var_preset.get()
        if name == "Manuell":
            return
        presets = {
            "Aggressiv": {"rsi_len": 14, "baseLong60": 41.0, "baseShort60": 59.0, "baseLong240": 41.0, "baseShort240": 59.0, "sl": 3.35, "tp": 8.25},
            "Normal": {"rsi_len": 14, "baseLong60": 40.5, "baseShort60": 59.5, "baseLong240": 40.5, "baseShort240": 59.5, "sl": 3.75, "tp": 7.5},
            "Konservativ": {"rsi_len": 14, "baseLong60": 39.5, "baseShort60": 60.5, "baseLong240": 39.5, "baseShort240": 60.5, "sl": 4.25, "tp": 6.5},
        }
        p = presets.get(name)
        if not p:
            return
        for coin, v in (self.rows or {}).items():
            v["rsi_len"].set(int(p["rsi_len"]))
            v["baseLong60"].set(float(p["baseLong60"]))
            v["baseShort60"].set(float(p["baseShort60"]))
            v["baseLong240"].set(float(p["baseLong240"]))
            v["baseShort240"].set(float(p["baseShort240"]))
            v["sl"].set(float(p["sl"]))
            v["tp"].set(float(p["tp"]))
        _logger_windows.info("CoinStrategyWindow preset applied: %s", name)

    def _save(self):
        try:
            self.cfg.setdefault("coin_overrides", {})
            for coin, v in (self.rows or {}).items():
                self.cfg["coin_overrides"].setdefault(coin, {})
                self.cfg["coin_overrides"][coin]["enabled"] = bool(v["enabled"].get())
                self.cfg["coin_overrides"][coin]["rsi_len"] = int(v["rsi_len"].get())
                self.cfg["coin_overrides"][coin]["baseLong60"] = float(v["baseLong60"].get())
                self.cfg["coin_overrides"][coin]["baseShort60"] = float(v["baseShort60"].get())
                self.cfg["coin_overrides"][coin]["baseLong240"] = float(v["baseLong240"].get())
                self.cfg["coin_overrides"][coin]["baseShort240"] = float(v["baseShort240"].get())
                slp = float(v["sl"].get()); tpp = float(v["tp"].get())
                # Engine expects sl_pct/tp_pct; keep legacy sl/tp too.
                self.cfg["coin_overrides"][coin]["sl_pct"] = slp
                self.cfg["coin_overrides"][coin]["tp_pct"] = tpp
                self.cfg["coin_overrides"][coin]["sl"] = slp
                self.cfg["coin_overrides"][coin]["tp"] = tpp

            # Mark that coin_overrides were authored via GUI so reload does not overwrite them
            self.cfg["_coin_overrides_from_gui"] = True

            _logger_windows.info("CoinStrategyWindow saved (%d coins)", len(self.rows or {}))
            if callable(self.on_save_callback):
                self.on_save_callback()
            if callable(self.on_after_save):
                self.on_after_save()
            messagebox.showinfo("OK", "Gespeichert.")
        except Exception as e:
            _logger_windows.exception("CoinStrategyWindow save failed: %s", e)
            messagebox.showerror("Fehler", f"Speichern fehlgeschlagen:\n{e}")