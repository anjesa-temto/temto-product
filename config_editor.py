"""
TEMTO Trading Bot - 100% COMPLETE Configuration Editor
ALLE Einstellungen aus cryptovision_temto_config.json editierbar!
8 TABS - 100% KOMPLETT - KEIN JSON-Fumeln mehr!
Version 5.4.0 - FINAL
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import json
import os
from pathlib import Path
from datetime import datetime
import shutil

# CONFIG FILE PATH
CONFIG_FILE = Path("cryptovision_temto_config.json")

# 25 COINS
ALL_COINS = [
    "ADAUSDT", "APTUSDT", "ARBUSDT", "AVAXUSDT", "BCHUSDT",
    "BNBUSDT", "BTCUSDT", "DOGEUSDT", "DOTUSDT", "ETHUSDT",
    "HBARUSDT", "INJUSDT", "LINKUSDT", "LTCUSDT", "MATICUSDT",
    "NEARUSDT", "OPUSDT", "SHIBUSDT", "SOLUSDT", "SUIUSDT",
    "TONUSDT", "TRXUSDT", "UNIUSDT", "XLMUSDT", "XRPUSDT"
]


class CompleteConfigEditor:
    """
    100% COMPLETE Config Editor - ALLE Settings editierbar!
    """
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("TEMTO 100% COMPLETE Config Editor v5.4.0")
        self.root.geometry("1600x900")
        self.root.configure(bg="#1e1e1e")
        
        # Load config
        self.config = self.load_config()
        
        # Widget storage
        self.widgets = {}
        
        # Build UI
        self.build_ui()
        
    def load_config(self):
        """Load config from JSON"""
        try:
            if CONFIG_FILE.exists():
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    config = json.load(f)
                    print(f"[OK] Config geladen: {CONFIG_FILE}")
                    print(f"[OK] Keys: {len(config)} top-level keys")
                    return config
            else:
                messagebox.showerror("Fehler", f"Config nicht gefunden:\n{CONFIG_FILE.absolute()}")
                self.root.destroy()
                exit(1)
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden:\n{e}")
            self.root.destroy()
            exit(1)
    
    def build_ui(self):
        """Build Complete UI with 8 Tabs"""
        
        # Header
        header = tk.Frame(self.root, bg="#2e2e2e", height=60)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        tk.Label(
            header,
            text="🚀 TEMTO 100% COMPLETE CONFIG EDITOR v5.4.0",
            font=("Arial", 16, "bold"),
            bg="#2e2e2e",
            fg="white"
        ).pack(side=tk.LEFT, padx=20, pady=15)
        
        tk.Label(
            header,
            text=f"File: {CONFIG_FILE} | ALL FIELDS EDITABLE!",
            font=("Arial", 10),
            bg="#2e2e2e",
            fg="#4caf50"
        ).pack(side=tk.RIGHT, padx=20, pady=15)
        
        # Create Notebook (Tabs)
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Style for tabs
        style = ttk.Style()
        style.configure('TNotebook.Tab', padding=[20, 10])
        
        # Tab 1: Pionex Futures
        tab1 = tk.Frame(notebook, bg="#1e1e1e")
        notebook.add(tab1, text="Pionex Futures")
        self.build_pionex_tab(tab1)
        
        # Tab 2: Coins Enable/Disable
        tab2 = tk.Frame(notebook, bg="#1e1e1e")
        notebook.add(tab2, text="Coins Enable/Disable")
        self.build_coins_tab(tab2)
        
        # Tab 3: Global Settings
        tab3 = tk.Frame(notebook, bg="#1e1e1e")
        notebook.add(tab3, text="Global Settings")
        self.build_global_tab(tab3)
        
        # Tab 4: BACKTEST Settings
        tab4 = tk.Frame(notebook, bg="#1e1e1e")
        notebook.add(tab4, text="📊 BACKTEST Settings")
        self.build_backtest_tab(tab4)
        
        # Tab 5: Strategy Settings
        tab5 = tk.Frame(notebook, bg="#1e1e1e")
        notebook.add(tab5, text="Strategy (RSI/MACD/ATR)")
        self.build_strategy_tab(tab5)
        
        # Tab 6: Chart Settings
        tab6 = tk.Frame(notebook, bg="#1e1e1e")
        notebook.add(tab6, text="Chart Settings")
        self.build_chart_tab(tab6)
        
        # Tab 7: Coin Overrides
        tab7 = tk.Frame(notebook, bg="#1e1e1e")
        notebook.add(tab7, text="Coin Overrides (SL/TP)")
        self.build_coin_overrides_tab(tab7)
        
        # Tab 8: Profiles
        tab8 = tk.Frame(notebook, bg="#1e1e1e")
        notebook.add(tab8, text="Profiles (Aggressiv/Normal)")
        self.build_profiles_tab(tab8)
        
        # Bottom Buttons
        button_frame = tk.Frame(self.root, bg="#1e1e1e")
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Reload Button
        tk.Button(
            button_frame,
            text="🔄 RELOAD",
            command=self.reload_config,
            bg="#ff9800",
            fg="white",
            font=("Arial", 12, "bold"),
            width=20
        ).pack(side=tk.LEFT, padx=5)
        
        # Save Button
        tk.Button(
            button_frame,
            text="💾 SPEICHERN (100%)",
            command=self.save_config,
            bg="#4caf50",
            fg="white",
            font=("Arial", 12, "bold"),
            width=20
        ).pack(side=tk.RIGHT, padx=5)
        
        # Status
        self.status_label = tk.Label(
            button_frame,
            text="100% ALLE Felder editierbar ✅",
            bg="#1e1e1e",
            fg="#4caf50",
            font=("Arial", 10)
        )
        self.status_label.pack(side=tk.RIGHT, padx=20)
    
    def build_pionex_tab(self, parent):
        """Tab 1: Pionex Futures Webhooks"""
        
        # Scroll Frame
        canvas = tk.Canvas(parent, bg="#1e1e1e", highlightthickness=0)
        scrollbar = tk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg="#1e1e1e")
        
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Title
        tk.Label(
            scrollable,
            text="Pionex Futures - Signal Listener (Webhook)",
            font=("Arial", 14, "bold"),
            bg="#1e1e1e",
            fg="white"
        ).pack(pady=10)
        
        # Global Settings
        global_frame = tk.LabelFrame(scrollable, text="Global", bg="#2e2e2e", fg="white", font=("Arial", 11, "bold"))
        global_frame.pack(fill=tk.X, padx=20, pady=10)
        
        pf = self.config.get("pionex_futures", {})
        
        enabled_var = tk.BooleanVar(value=pf.get("enabled", False))
        self.widgets["pionex_futures_enabled"] = enabled_var
        tk.Checkbutton(global_frame, text="Enabled", variable=enabled_var, bg="#2e2e2e", fg="white", selectcolor="#1e1e1e", font=("Arial", 11)).pack(anchor="w", padx=10, pady=5)
        
        cooldown_frame = tk.Frame(global_frame, bg="#2e2e2e")
        cooldown_frame.pack(anchor="w", padx=10, pady=5)
        tk.Label(cooldown_frame, text="Cooldown (sec):", bg="#2e2e2e", fg="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        cooldown_var = tk.StringVar(value=str(pf.get("cooldown_seconds", 5)))
        self.widgets["pionex_futures_cooldown"] = cooldown_var
        tk.Entry(cooldown_frame, textvariable=cooldown_var, width=10, bg="#1e1e1e", fg="white", insertbackground="white").pack(side=tk.LEFT)
        
        # Send On
        send_on_frame = tk.Frame(global_frame, bg="#2e2e2e")
        send_on_frame.pack(anchor="w", padx=10, pady=5)
        tk.Label(send_on_frame, text="Send on:", bg="#2e2e2e", fg="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        send_on = pf.get("send_on", {})
        for sig in ["LONG", "SHORT", "EXIT_LONG", "EXIT_SHORT"]:
            var = tk.BooleanVar(value=send_on.get(sig, True))
            self.widgets[f"send_on_{sig}"] = var
            tk.Checkbutton(send_on_frame, text=sig, variable=var, bg="#2e2e2e", fg="white", selectcolor="#1e1e1e", font=("Arial", 10)).pack(side=tk.LEFT, padx=5)
        
        # Coins Table
        table_frame = tk.Frame(scrollable, bg="#2e2e2e")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Header
        header = tk.Frame(table_frame, bg="#3e3e3e")
        header.pack(fill=tk.X, padx=5, pady=5)
        tk.Label(header, text="Coin", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=12, anchor="w").pack(side=tk.LEFT, padx=2)
        tk.Label(header, text="En", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=5).pack(side=tk.LEFT, padx=2)
        tk.Label(header, text="Webhook URL", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=60, anchor="w").pack(side=tk.LEFT, padx=2)
        tk.Label(header, text="Signal Type UUID", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=40, anchor="w").pack(side=tk.LEFT, padx=2)
        
        # Rows
        bots = self.config.get("pionex_futures_bots", {})
        for coin in ALL_COINS:
            bot = bots.get(coin, {})
            row = tk.Frame(table_frame, bg="#1e1e1e")
            row.pack(fill=tk.X, padx=5, pady=1)
            
            tk.Label(row, text=coin, bg="#1e1e1e", fg="white", width=12, anchor="w", font=("Arial", 9)).pack(side=tk.LEFT, padx=2)
            
            en_var = tk.BooleanVar(value=bot.get("enabled", False))
            self.widgets[f"pf_{coin}_enabled"] = en_var
            tk.Checkbutton(row, variable=en_var, bg="#1e1e1e", selectcolor="#2e2e2e").pack(side=tk.LEFT, padx=2)
            
            url_var = tk.StringVar(value=bot.get("url", ""))
            self.widgets[f"pf_{coin}_url"] = url_var
            tk.Entry(row, textvariable=url_var, width=70, bg="#2e2e2e", fg="white", insertbackground="white", font=("Arial", 9)).pack(side=tk.LEFT, padx=2)
            
            st_var = tk.StringVar(value=bot.get("signal_type", ""))
            self.widgets[f"pf_{coin}_signal_type"] = st_var
            tk.Entry(row, textvariable=st_var, width=45, bg="#2e2e2e", fg="white", insertbackground="white", font=("Arial", 9)).pack(side=tk.LEFT, padx=2)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def build_coins_tab(self, parent):
        """Tab 2: Coins Enable/Disable"""
        tk.Label(parent, text="Coins aktivieren/deaktivieren", font=("Arial", 14, "bold"), bg="#1e1e1e", fg="white").pack(pady=10)
        tk.Label(parent, text="Diese Coins werden vom Bot überwacht", bg="#1e1e1e", fg="#888", font=("Arial", 10)).pack(pady=5)
        
        grid = tk.Frame(parent, bg="#1e1e1e")
        grid.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        coins_cfg = self.config.get("coins", {})
        row, col = 0, 0
        for coin in ALL_COINS:
            cfg = coins_cfg.get(coin, {})
            var = tk.BooleanVar(value=cfg.get("enabled", False))
            self.widgets[f"coin_{coin}_enabled"] = var
            tk.Checkbutton(grid, text=f"{coin} ({cfg.get('name', coin)})", variable=var, bg="#1e1e1e", fg="white", selectcolor="#2e2e2e", font=("Arial", 11), anchor="w", width=25).grid(row=row, column=col, sticky="w", padx=10, pady=5)
            col += 1
            if col >= 5:
                col, row = 0, row + 1
    
    def build_global_tab(self, parent):
        """Tab 3: Global Settings - ERWEITERT!"""
        canvas = tk.Canvas(parent, bg="#1e1e1e", highlightthickness=0)
        scrollbar = tk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg="#1e1e1e")
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        tk.Label(scrollable, text="Globale Einstellungen", font=("Arial", 14, "bold"), bg="#1e1e1e", fg="white").pack(pady=10)
        
        # Mode
        mode_frame = tk.LabelFrame(scrollable, text="Trading Mode", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        mode_frame.pack(fill=tk.X, padx=20, pady=10)
        mode_var = tk.StringVar(value=self.config.get("mode", "paper"))
        self.widgets["mode"] = mode_var
        tk.Radiobutton(mode_frame, text="Paper (Simulation)", variable=mode_var, value="paper", bg="#2e2e2e", fg="white", selectcolor="#1e1e1e", font=("Arial", 11)).pack(anchor="w", padx=10, pady=5)
        tk.Radiobutton(mode_frame, text="Live (ECHT!)", variable=mode_var, value="live", bg="#2e2e2e", fg="#ff5555", selectcolor="#1e1e1e", font=("Arial", 11, "bold")).pack(anchor="w", padx=10, pady=5)
        
        # Paper Settings
        paper_frame = tk.LabelFrame(scrollable, text="Paper Trading", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        paper_frame.pack(fill=tk.X, padx=20, pady=10)
        
        paper_settings = [
            ("Start Balance USDT:", "paper_start_balance_usdt", 1000.0),
            ("Trade Size USDT:", "paper_trade_usdt", 50.0),
            ("Fee Rate:", "paper_fee_rate", 0.0004)
        ]
        
        for label, key, default in paper_settings:
            f = tk.Frame(paper_frame, bg="#2e2e2e")
            f.pack(fill=tk.X, padx=10, pady=5)
            tk.Label(f, text=label, bg="#2e2e2e", fg="white", width=20, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
            var = tk.StringVar(value=str(self.config.get(key, default)))
            self.widgets[key] = var
            tk.Entry(f, textvariable=var, width=15, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        # System Settings - NEU!
        system_frame = tk.LabelFrame(scrollable, text="System Settings", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        system_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # use_coin_overrides - WICHTIG!
        use_overrides_var = tk.BooleanVar(value=self.config.get("use_coin_overrides", True))
        self.widgets["use_coin_overrides"] = use_overrides_var
        tk.Checkbutton(system_frame, text="Use Coin Overrides (Tab 7 aktivieren!)", variable=use_overrides_var, bg="#2e2e2e", fg="white", selectcolor="#1e1e1e", font=("Arial", 11, "bold")).pack(anchor="w", padx=10, pady=5)
        
        # journal_file
        journal_frame = tk.Frame(system_frame, bg="#2e2e2e")
        journal_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(journal_frame, text="Journal File:", bg="#2e2e2e", fg="white", width=20, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
        journal_var = tk.StringVar(value=self.config.get("journal_file", "events_journal.csv"))
        self.widgets["journal_file"] = journal_var
        tk.Entry(journal_frame, textvariable=journal_var, width=30, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        # window_maximize_on_open
        win_max_var = tk.BooleanVar(value=self.config.get("window_maximize_on_open", False))
        self.widgets["window_maximize_on_open"] = win_max_var
        tk.Checkbutton(system_frame, text="Window Maximize On Open", variable=win_max_var, bg="#2e2e2e", fg="white", selectcolor="#1e1e1e", font=("Arial", 11)).pack(anchor="w", padx=10, pady=5)
        
        # ui_price_interval_ms
        ui_frame = tk.Frame(system_frame, bg="#2e2e2e")
        ui_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(ui_frame, text="UI Price Interval (ms):", bg="#2e2e2e", fg="white", width=20, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
        ui_interval_var = tk.StringVar(value=str(self.config.get("ui_price_interval_ms", 200)))
        self.widgets["ui_price_interval_ms"] = ui_interval_var
        tk.Entry(ui_frame, textvariable=ui_interval_var, width=10, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        # Other
        other_frame = tk.LabelFrame(scrollable, text="Andere", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        other_frame.pack(fill=tk.X, padx=20, pady=10)
        
        bools = [
            ("Kill Switch", "kill_switch", False, "#ff5555"),
            ("Sound aktiviert", "sound_enabled", True, "white"),
            ("Allow Live Trading", "allow_live_trading", False, "#ff5555")
        ]
        
        for label, key, default, fg in bools:
            var = tk.BooleanVar(value=self.config.get(key, default))
            self.widgets[key] = var
            tk.Checkbutton(other_frame, text=label, variable=var, bg="#2e2e2e", fg=fg, selectcolor="#1e1e1e", font=("Arial", 11)).pack(anchor="w", padx=10, pady=5)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def build_backtest_tab(self, parent):
        """Tab 4: BACKTEST Settings - ERWEITERT!"""
        canvas = tk.Canvas(parent, bg="#1e1e1e", highlightthickness=0)
        scrollbar = tk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg="#1e1e1e")
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        tk.Label(scrollable, text="📊 BACKTEST Einstellungen", font=("Arial", 14, "bold"), bg="#1e1e1e", fg="white").pack(pady=10)
        
        # Start From UTC - NEU!
        start_frame = tk.LabelFrame(scrollable, text="Backtest Start Datum", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        start_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(start_frame, text="Start from UTC (Format: YYYY-MM-DD HH:MM:SS):", bg="#2e2e2e", fg="white", font=("Arial", 11)).pack(anchor="w", padx=10, pady=5)
        start_utc_var = tk.StringVar(value=self.config.get("start_from_utc", "2024-12-04 00:00:00"))
        self.widgets["start_from_utc"] = start_utc_var
        tk.Entry(start_frame, textvariable=start_utc_var, width=30, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(anchor="w", padx=10, pady=5)
        
        # Kline Limits
        kline_frame = tk.LabelFrame(scrollable, text="Kline Limits (Candlestick History)", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        kline_frame.pack(fill=tk.X, padx=20, pady=10)
        
        klines = [
            ("15m Klines:", "kline_limit_15m", 800),
            ("1h Klines:", "kline_limit_1h", 500),
            ("4h Klines:", "kline_limit_4h", 500)
        ]
        
        for label, key, default in klines:
            f = tk.Frame(kline_frame, bg="#2e2e2e")
            f.pack(fill=tk.X, padx=10, pady=5)
            tk.Label(f, text=label, bg="#2e2e2e", fg="white", width=20, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
            var = tk.StringVar(value=str(self.config.get(key, default)))
            self.widgets[key] = var
            tk.Entry(f, textvariable=var, width=10, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        # Other Backtest
        other_frame = tk.LabelFrame(scrollable, text="Andere Backtest Settings", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        other_frame.pack(fill=tk.X, padx=20, pady=10)
        
        others = [
            ("Refresh Interval (sec):", "refresh_interval", 60),
            ("REST Fallback Interval (sec):", "rest_fallback_interval", 5),
            ("REST Price Poll (sec):", "rest_price_poll_s", 5),
            ("Max Workers:", "max_workers", 16),
            ("Signal Cooldown (min):", "signal_cooldown_minutes", 60),
            ("Sound Cooldown (min):", "sound_cooldown_minutes", 10)
        ]
        
        for label, key, default in others:
            f = tk.Frame(other_frame, bg="#2e2e2e")
            f.pack(fill=tk.X, padx=10, pady=5)
            tk.Label(f, text=label, bg="#2e2e2e", fg="white", width=30, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
            var = tk.StringVar(value=str(self.config.get(key, default)))
            self.widgets[key] = var
            tk.Entry(f, textvariable=var, width=10, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def build_strategy_tab(self, parent):
        """Tab 5: Strategy Settings"""
        canvas = tk.Canvas(parent, bg="#1e1e1e", highlightthickness=0)
        scrollbar = tk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg="#1e1e1e")
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        tk.Label(scrollable, text="Strategy Settings (RSI/MACD/ATR/EMA)", font=("Arial", 14, "bold"), bg="#1e1e1e", fg="white").pack(pady=10)
        
        # RSI
        rsi_frame = tk.LabelFrame(scrollable, text="RSI Settings", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        rsi_frame.pack(fill=tk.X, padx=20, pady=10)
        
        rsi_settings = [
            ("Use Adaptive RSI:", "use_adaptive_rsi", False, "bool"),
            ("Adaptive Strength:", "adaptive_strength", 10.0, "float"),
            ("RSI Length:", "rsi_len", 14, "int")
        ]
        
        for label, key, default, dtype in rsi_settings:
            f = tk.Frame(rsi_frame, bg="#2e2e2e")
            f.pack(fill=tk.X, padx=10, pady=5)
            tk.Label(f, text=label, bg="#2e2e2e", fg="white", width=25, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
            if dtype == "bool":
                var = tk.BooleanVar(value=self.config.get(key, default))
                tk.Checkbutton(f, variable=var, bg="#2e2e2e", selectcolor="#1e1e1e").pack(side=tk.LEFT)
            else:
                var = tk.StringVar(value=str(self.config.get(key, default)))
                tk.Entry(f, textvariable=var, width=10, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
            self.widgets[key] = var
        
        # MACD
        macd_frame = tk.LabelFrame(scrollable, text="MACD Settings", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        macd_frame.pack(fill=tk.X, padx=20, pady=10)
        
        macd_settings = [
            ("MACD Fast:", "macd_fast", 12),
            ("MACD Slow:", "macd_slow", 26),
            ("MACD Signal:", "macd_signal", 9)
        ]
        
        for label, key, default in macd_settings:
            f = tk.Frame(macd_frame, bg="#2e2e2e")
            f.pack(fill=tk.X, padx=10, pady=5)
            tk.Label(f, text=label, bg="#2e2e2e", fg="white", width=25, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
            var = tk.StringVar(value=str(self.config.get(key, default)))
            self.widgets[key] = var
            tk.Entry(f, textvariable=var, width=10, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        # ATR
        atr_frame = tk.LabelFrame(scrollable, text="ATR Settings", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        atr_frame.pack(fill=tk.X, padx=20, pady=10)
        
        atr_settings = [
            ("Use ATR SL:", "use_atr_sl", False, "bool"),
            ("ATR SL Factor:", "atr_sl_factor", 1.2, "float"),
            ("Use ATR TP:", "use_atr_tp", False, "bool"),
            ("ATR TP Factor:", "atr_tp_factor", 2.0, "float"),
            ("ATR Length:", "atr_len", 14, "int"),
            ("ATR SMA Length:", "atr_sma_len", 200, "int")
        ]
        
        for label, key, default, dtype in atr_settings:
            f = tk.Frame(atr_frame, bg="#2e2e2e")
            f.pack(fill=tk.X, padx=10, pady=5)
            tk.Label(f, text=label, bg="#2e2e2e", fg="white", width=25, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
            if dtype == "bool":
                var = tk.BooleanVar(value=self.config.get(key, default))
                tk.Checkbutton(f, variable=var, bg="#2e2e2e", selectcolor="#1e1e1e").pack(side=tk.LEFT)
            else:
                var = tk.StringVar(value=str(self.config.get(key, default)))
                tk.Entry(f, textvariable=var, width=10, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
            self.widgets[key] = var
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def build_chart_tab(self, parent):
        """Tab 6: Chart Settings - ERWEITERT!"""
        canvas = tk.Canvas(parent, bg="#1e1e1e", highlightthickness=0)
        scrollbar = tk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg="#1e1e1e")
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        tk.Label(scrollable, text="Chart Settings", font=("Arial", 14, "bold"), bg="#1e1e1e", fg="white").pack(pady=10)
        
        # Chart Display
        disp_frame = tk.LabelFrame(scrollable, text="Chart Display", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        disp_frame.pack(fill=tk.X, padx=20, pady=10)
        
        chart_bools = [
            ("Show EMA", "chart_show_ema"),
            ("Show RSI", "chart_show_rsi"),
            ("Show MACD", "chart_show_macd"),
            ("Show Volume", "chart_show_volume"),
            ("Show Signal Text", "chart_show_signal_text"),
            ("Table Show RSI Colors", "table_show_rsi_colors")
        ]
        
        for label, key in chart_bools:
            var = tk.BooleanVar(value=self.config.get(key, False))
            self.widgets[key] = var
            tk.Checkbutton(disp_frame, text=label, variable=var, bg="#2e2e2e", fg="white", selectcolor="#1e1e1e", font=("Arial", 11)).pack(anchor="w", padx=10, pady=5)
        
        # Chart Settings
        chart_frame = tk.LabelFrame(scrollable, text="Chart Settings", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        chart_frame.pack(fill=tk.X, padx=20, pady=10)
        
        settings = [
            ("Max Signal Labels:", "chart_max_signal_labels", 35, "int"),
            ("Chart Timeframe:", "chart_timeframe", "15m", "str")
        ]
        
        for label, key, default, dtype in settings:
            f = tk.Frame(chart_frame, bg="#2e2e2e")
            f.pack(fill=tk.X, padx=10, pady=5)
            tk.Label(f, text=label, bg="#2e2e2e", fg="white", width=25, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
            var = tk.StringVar(value=str(self.config.get(key, default)))
            self.widgets[key] = var
            tk.Entry(f, textvariable=var, width=15, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        # Moving Average Settings - NEU!
        ma_frame = tk.LabelFrame(scrollable, text="Moving Average Settings", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        ma_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # MA Mode
        ma_mode_frame = tk.Frame(ma_frame, bg="#2e2e2e")
        ma_mode_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(ma_mode_frame, text="MA Mode:", bg="#2e2e2e", fg="white", width=25, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
        ma_mode_var = tk.StringVar(value=self.config.get("chart_ma_mode", "SMA"))
        self.widgets["chart_ma_mode"] = ma_mode_var
        ttk.Combobox(ma_mode_frame, textvariable=ma_mode_var, values=["SMA", "EMA"], state="readonly", width=10).pack(side=tk.LEFT, padx=5)
        
        # MA Periods
        ma_periods_frame = tk.Frame(ma_frame, bg="#2e2e2e")
        ma_periods_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(ma_periods_frame, text="MA Periods (comma-separated):", bg="#2e2e2e", fg="white", width=25, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
        ma_periods = self.config.get("chart_ma_periods", [7, 25, 99])
        ma_periods_str = ",".join(str(x) for x in ma_periods)
        ma_periods_var = tk.StringVar(value=ma_periods_str)
        self.widgets["chart_ma_periods"] = ma_periods_var
        tk.Entry(ma_periods_frame, textvariable=ma_periods_var, width=20, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        # MA Enabled Periods
        ma_enabled_frame = tk.Frame(ma_frame, bg="#2e2e2e")
        ma_enabled_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(ma_enabled_frame, text="MA Enabled Periods:", bg="#2e2e2e", fg="white", width=25, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
        ma_enabled = self.config.get("chart_ma_enabled_periods", [7, 25, 99])
        ma_enabled_str = ",".join(str(x) for x in ma_enabled)
        ma_enabled_var = tk.StringVar(value=ma_enabled_str)
        self.widgets["chart_ma_enabled_periods"] = ma_enabled_var
        tk.Entry(ma_enabled_frame, textvariable=ma_enabled_var, width=20, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def build_coin_overrides_tab(self, parent):
        """Tab 7: Coin Overrides (per-coin SL/TP)"""
        # Strategy Profile Selector - Apply to ALL
        global_profile_frame = tk.LabelFrame(parent, text="🎯 Strategy Profiles (Apply to ALL)", bg="#2e2e2e", fg="#4caf50", font=("Arial", 12, "bold"))
        global_profile_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(global_profile_frame, text="Profile:", bg="#2e2e2e", fg="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=10)
        
        self.global_strategy_var = tk.StringVar(value="Profil 2: NEUTRAL")
        profile_dropdown = ttk.Combobox(
            global_profile_frame,
            textvariable=self.global_strategy_var,
            values=["Profil 1: AGGRESSIV", "Profil 2: NEUTRAL", "Profil 3: KONSERVATIV"],
            state="readonly",
            width=30,
            font=("Arial", 11)
        )
        profile_dropdown.pack(side=tk.LEFT, padx=10)
        
        tk.Button(
            global_profile_frame,
            text="Apply to ALL 25 Coins",
            command=self.apply_strategy_to_all,
            bg="#ff9800",
            fg="white",
            font=("Arial", 11, "bold")
        ).pack(side=tk.LEFT, padx=10)
        
        tk.Button(
            global_profile_frame,
            text="⭐ Load OPTIMIZED 2026 ⭐",
            command=self.load_optimized_2026,
            bg="#9c27b0",
            fg="white",
            font=("Arial", 11, "bold")
        ).pack(side=tk.LEFT, padx=10)
        
        
        
        
        
        # COMPLETE TABLE OVERVIEW - ALLE Einstellungen!
        complete_table_frame = tk.LabelFrame(parent, text="📊 KOMPLETTE Übersicht - Alle Einstellungen", bg="#2e2e2e", fg="#4caf50", font=("Arial", 12, "bold"))
        complete_table_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Horizontal + Vertical Scrollbars
        h_scrollbar = tk.Scrollbar(complete_table_frame, orient=tk.HORIZONTAL)
        v_scrollbar = tk.Scrollbar(complete_table_frame, orient=tk.VERTICAL)
        
        table_canvas = tk.Canvas(
            complete_table_frame,
            bg="#2e2e2e",
            highlightthickness=0,
            xscrollcommand=h_scrollbar.set,
            yscrollcommand=v_scrollbar.set
        )
        
        h_scrollbar.config(command=table_canvas.xview)
        v_scrollbar.config(command=table_canvas.yview)
        
        table_scrollable = tk.Frame(table_canvas, bg="#2e2e2e")
        table_scrollable.bind("<Configure>", lambda e: table_canvas.configure(scrollregion=table_canvas.bbox("all")))
        table_canvas.create_window((0, 0), window=table_scrollable, anchor="nw")
        
        # HEADER
        header = tk.Frame(table_scrollable, bg="#3e3e3e")
        header.pack(fill=tk.X, padx=2, pady=2)
        
        headers = [
            ("Coin", 10), ("Profile", 16), 
            ("L60", 5), ("L240", 5), ("S60", 5), ("S240", 5),
            ("SL%", 5), ("TP%", 5), ("ATR", 5),
            ("EMA", 5), ("MACD", 5), ("ATRSL", 6),
            ("ExitRSI", 6), ("ExitFrac", 6),
            ("BETrig", 6), ("BEBuf", 5), ("ReqSig", 6)
        ]
        
        for text, width in headers:
            tk.Label(header, text=text, bg="#3e3e3e", fg="white", 
                    font=("Arial", 9, "bold"), width=width).pack(side=tk.LEFT, padx=1)
        
        # Profile definitions
        # Standard Profiles
        profiles_full = {
            "Profil 1: AGGRESSIV": {
                "baseLong60": 30.0, "baseLong240": 28.0,
                "baseShort60": 82.0, "baseShort240": 78.0,
                "sl_pct": 4.0, "tp_pct": 11.0, "atr_sl_factor": 3.2,
                "use_ema200_filter": False, "use_macd_filter": False,
                "use_atr_sl": True, "partial_exit_rsi": 52.0,
                "partial_exit_frac": 0.5, "be_trigger_pct": 2.5,
                "be_fee_buffer_pct": 0.1, "required_signals": 1
            },
            "Profil 2: NEUTRAL": {
                "baseLong60": 36.0, "baseLong240": 33.0,
                "baseShort60": 78.0, "baseShort240": 74.0,
                "sl_pct": 3.3, "tp_pct": 8.5, "atr_sl_factor": 2.7,
                "use_ema200_filter": True, "use_macd_filter": False,
                "use_atr_sl": True, "partial_exit_rsi": 52.0,
                "partial_exit_frac": 0.5, "be_trigger_pct": 2.0,
                "be_fee_buffer_pct": 0.1, "required_signals": 1
            },
            "Profil 3: KONSERVATIV": {
                "baseLong60": 40.0, "baseLong240": 37.0,
                "baseShort60": 72.0, "baseShort240": 67.0,
                "sl_pct": 2.9, "tp_pct": 6.75, "atr_sl_factor": 2.3,
                "use_ema200_filter": True, "use_macd_filter": False,
                "use_atr_sl": True, "partial_exit_rsi": 52.0,
                "partial_exit_frac": 0.5, "be_trigger_pct": 2.0,
                "be_fee_buffer_pct": 0.1, "required_signals": 1
            }
        }
        
        # OPTIMIZED 2026 - Coin-specific values
        optimized_2026_data = {
            "BTCUSDT": {"baseLong60": 36, "baseLong240": 34, "baseShort60": 74, "baseShort240": 72, "sl_pct": 2.5, "tp_pct": 8.0, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "ETHUSDT": {"baseLong60": 42, "baseLong240": 40, "baseShort60": 72, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 8.0, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "BNBUSDT": {"baseLong60": 39, "baseLong240": 36, "baseShort60": 73, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "SOLUSDT": {"baseLong60": 52, "baseLong240": 49, "baseShort60": 69, "baseShort240": 66, "sl_pct": 3.0, "tp_pct": 9.0, "atr_sl_factor": 2.8, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 62, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "AVAXUSDT": {"baseLong60": 54, "baseLong240": 51, "baseShort60": 68, "baseShort240": 65, "sl_pct": 3.0, "tp_pct": 9.0, "atr_sl_factor": 2.8, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 62, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "DOGEUSDT": {"baseLong60": 57, "baseLong240": 54, "baseShort60": 65, "baseShort240": 62, "sl_pct": 3.5, "tp_pct": 10.0, "atr_sl_factor": 3.0, "use_ema200_filter": True, "use_macd_filter": False, "use_atr_sl": True, "partial_exit_rsi": 65, "partial_exit_frac": 0.5, "be_trigger_pct": 3.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "SHIBUSDT": {"baseLong60": 58, "baseLong240": 55, "baseShort60": 64, "baseShort240": 61, "sl_pct": 3.5, "tp_pct": 10.0, "atr_sl_factor": 3.0, "use_ema200_filter": True, "use_macd_filter": False, "use_atr_sl": True, "partial_exit_rsi": 65, "partial_exit_frac": 0.5, "be_trigger_pct": 3.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "ADAUSDT": {"baseLong60": 40, "baseLong240": 37, "baseShort60": 72, "baseShort240": 69, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "XRPUSDT": {"baseLong60": 39, "baseLong240": 36, "baseShort60": 73, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "DOTUSDT": {"baseLong60": 42, "baseLong240": 39, "baseShort60": 71, "baseShort240": 68, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "MATICUSDT": {"baseLong60": 45, "baseLong240": 42, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "LINKUSDT": {"baseLong60": 56, "baseLong240": 53, "baseShort60": 66, "baseShort240": 63, "sl_pct": 3.0, "tp_pct": 9.0, "atr_sl_factor": 2.8, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 62, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "LTCUSDT": {"baseLong60": 38, "baseLong240": 35, "baseShort60": 74, "baseShort240": 71, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "TRXUSDT": {"baseLong60": 44, "baseLong240": 41, "baseShort60": 71, "baseShort240": 68, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "NEARUSDT": {"baseLong60": 50, "baseLong240": 47, "baseShort60": 69, "baseShort240": 66, "sl_pct": 3.0, "tp_pct": 8.5, "atr_sl_factor": 2.7, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 61, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "OPUSDT": {"baseLong60": 46, "baseLong240": 43, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "TONUSDT": {"baseLong60": 49, "baseLong240": 46, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.5, "atr_sl_factor": 2.7, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 61, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "HBARUSDT": {"baseLong60": 51, "baseLong240": 48, "baseShort60": 69, "baseShort240": 66, "sl_pct": 3.0, "tp_pct": 8.5, "atr_sl_factor": 2.7, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 61, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "INJUSDT": {"baseLong60": 56, "baseLong240": 53, "baseShort60": 66, "baseShort240": 63, "sl_pct": 3.2, "tp_pct": 9.5, "atr_sl_factor": 2.9, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 62, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "SUIUSDT": {"baseLong60": 55, "baseLong240": 52, "baseShort60": 67, "baseShort240": 64, "sl_pct": 3.2, "tp_pct": 9.0, "atr_sl_factor": 2.9, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 62, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "XLMUSDT": {"baseLong60": 44, "baseLong240": 41, "baseShort60": 71, "baseShort240": 68, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "UNIUSDT": {"baseLong60": 46, "baseLong240": 43, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "BCHUSDT": {"baseLong60": 42, "baseLong240": 40, "baseShort60": 72, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "ARBUSDT": {"baseLong60": 45, "baseLong240": 42, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "APTUSDT": {"baseLong60": 42, "baseLong240": 40, "baseShort60": 72, "baseShort240": 70, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
        }
        
        self.complete_table_vars = {}
        
        # ROWS for all 25 coins
        for coin in ALL_COINS:
            overrides = self.config.get("coin_overrides", {})
            override = overrides.get(coin, {})
            
            row = tk.Frame(table_scrollable, bg="#1e1e1e")
            row.pack(fill=tk.X, padx=2, pady=1)
            
            # Coin name
            tk.Label(row, text=coin[:7], bg="#1e1e1e", fg="white", 
                    width=10, font=("Arial", 8)).pack(side=tk.LEFT, padx=1)
            
            # Profile dropdown
            profile_var = tk.StringVar(value="Custom")
            
            # Detect current profile
            current_vals = {
                "baseLong60": override.get("baseLong60", 42.0),
                "baseShort60": override.get("baseShort60", 58.0),
                "sl_pct": override.get("sl_pct", 2.5)
            }
            
            for prof_name, prof_data in profiles_full.items():
                if (abs(current_vals["baseLong60"] - prof_data["baseLong60"]) < 0.1 and
                    abs(current_vals["baseShort60"] - prof_data["baseShort60"]) < 0.1):
                    profile_var.set(prof_name[:9])  # Short name
                    break
            
            profile_combo = ttk.Combobox(
                row, textvariable=profile_var,
                values=["AGR", "NEU", "KON", "Custom"],
                state="readonly", width=14, font=("Arial", 8)
            )
            profile_combo.pack(side=tk.LEFT, padx=1)
            
            # Value labels
            value_labels = {}
            
            fields = [
                ("baseLong60", 5, "%.0f"),
                ("baseLong240", 5, "%.0f"),
                ("baseShort60", 5, "%.0f"),
                ("baseShort240", 5, "%.0f"),
                ("sl_pct", 5, "%.1f"),
                ("tp_pct", 5, "%.1f"),
                ("atr_sl_factor", 5, "%.1f"),
            ]
            
            for key, width, fmt in fields:
                val = override.get(key, 42.0 if "Long" in key else 58.0 if "Short" in key else 2.5)
                text = fmt % val
                label = tk.Label(row, text=text, bg="#1e1e1e", fg="white", 
                               width=width, font=("Arial", 8))
                label.pack(side=tk.LEFT, padx=1)
                value_labels[key] = label
            
            # Boolean fields as AN/AUS
            bool_fields = [
                ("use_ema200_filter", 5),
                ("use_macd_filter", 5),
                ("use_atr_sl", 6)
            ]
            
            for key, width in bool_fields:
                val = override.get(key, True)
                text = "AN" if val else "AUS"
                color = "#4caf50" if val else "#ff5555"
                label = tk.Label(row, text=text, bg="#1e1e1e", fg=color, 
                               width=width, font=("Arial", 8, "bold"))
                label.pack(side=tk.LEFT, padx=1)
                value_labels[key] = label
            
            # More fields
            more_fields = [
                ("partial_exit_rsi", 6, "%.0f"),
                ("partial_exit_frac", 6, "%.1f"),
                ("be_trigger_pct", 6, "%.1f"),
                ("be_fee_buffer_pct", 5, "%.1f"),
                ("required_signals", 6, "%d")
            ]
            
            for key, width, fmt in more_fields:
                val = override.get(key, 52.0 if "rsi" in key else 0.5 if "frac" in key else 2.0 if "trigger" in key else 0.1 if "buffer" in key else 1)
                text = fmt % val
                label = tk.Label(row, text=text, bg="#1e1e1e", fg="white", 
                               width=width, font=("Arial", 8))
                label.pack(side=tk.LEFT, padx=1)
                value_labels[key] = label
            
            self.complete_table_vars[coin] = {
                "profile_var": profile_var,
                "labels": value_labels
            }
            
            # Auto-update function
            def make_update(coin_name, labels, pvar):
                def update(event=None):
                    prof = pvar.get()
                    prof_map = {"AGR": "Profil 1: AGGRESSIV", "NEU": "Profil 2: NEUTRAL", 
                               "KON": "Profil 3: KONSERVATIV"}
                    
                    if prof not in prof_map:
                        return
                    
                    prof_name = prof_map[prof]
                    data = profiles_full[prof_name]
                    
                    # Update all labels
                    for key in ["baseLong60", "baseLong240", "baseShort60", "baseShort240", 
                               "sl_pct", "tp_pct", "atr_sl_factor"]:
                        if key in labels:
                            fmt = "%.0f" if "Long" in key or "Short" in key else "%.1f"
                            labels[key].config(text=fmt % data[key])
                    
                    # Update booleans
                    for key in ["use_ema200_filter", "use_macd_filter", "use_atr_sl"]:
                        if key in labels:
                            val = data[key]
                            labels[key].config(text="AN" if val else "AUS", 
                                             fg="#4caf50" if val else "#ff5555")
                    
                    # Update more fields
                    for key in ["partial_exit_rsi", "partial_exit_frac", "be_trigger_pct", 
                               "be_fee_buffer_pct", "required_signals"]:
                        if key in labels:
                            val = data[key]
                            fmt = "%.0f" if key == "partial_exit_rsi" or key == "required_signals" else "%.1f"
                            labels[key].config(text=fmt % val)
                    
                    # CRITICAL FIX: Update config DIRECTLY!
                    if "coin_overrides" not in self.config:
                        self.config["coin_overrides"] = {}
                    
                    config_data = data.copy()
                    config_data["bLong60"] = config_data["baseLong60"]
                    config_data["bLong240"] = config_data["baseLong240"]
                    config_data["bShort60"] = config_data["baseShort60"]
                    config_data["bShort240"] = config_data["baseShort240"]
                    
                    self.config["coin_overrides"][coin_name] = config_data
                    
                    # Update widgets IF they exist
                    for key, value in data.items():
                        widget_key = f"override_{coin_name}_{key}"
                        if widget_key in self.widgets:
                            if isinstance(value, bool):
                                self.widgets[widget_key].set(value)
                            else:
                                self.widgets[widget_key].set(str(value))
                
                return update
            
            update_func = make_update(coin, value_labels, profile_var)
            profile_combo.bind("<<ComboboxSelected>>", update_func)
        
        # Pack scrollbars and canvas
        table_canvas.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        complete_table_frame.grid_rowconfigure(0, weight=1)
        complete_table_frame.grid_columnconfigure(0, weight=1)
        
        # Separator
        ttk.Separator(parent, orient='horizontal').pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(parent, text="Coin Overrides - Pro Coin SL/TP Einstellungen", font=("Arial", 14, "bold"), bg="#1e1e1e", fg="white").pack(pady=10)
        tk.Label(parent, text="Wähle einen Coin zum Editieren:", bg="#1e1e1e", fg="#888", font=("Arial", 10)).pack(pady=5)
        
        # Coin selector
        selector_frame = tk.Frame(parent, bg="#1e1e1e")
        selector_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(selector_frame, text="Coin:", bg="#1e1e1e", fg="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        selected_coin = tk.StringVar(value=ALL_COINS[0])
        self.selected_override_coin = selected_coin
        
        coin_menu = ttk.Combobox(selector_frame, textvariable=selected_coin, values=ALL_COINS, state="readonly", width=15, font=("Arial", 11))
        coin_menu.pack(side=tk.LEFT, padx=5)
        
        # Override editor frame
        editor_frame = tk.LabelFrame(parent, text="Override Settings", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        editor_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self.override_editor_frame = editor_frame
        
        # Build initial editor
        self.build_override_editor(selected_coin.get())
        
        # Update on change
        coin_menu.bind("<<ComboboxSelected>>", lambda e: self.build_override_editor(selected_coin.get()))
    
    def build_override_editor(self, coin):
        """Build override editor for specific coin"""
        # Clear frame
        for widget in self.override_editor_frame.winfo_children():
            widget.destroy()
        
        # Add scrollbar
        canvas = tk.Canvas(self.override_editor_frame, bg="#2e2e2e", highlightthickness=0)
        scrollbar = tk.Scrollbar(self.override_editor_frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg="#2e2e2e")
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Per-Coin Profile Selector
        coin_profile_frame = tk.Frame(scrollable, bg="#2e2e2e")
        coin_profile_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(
            coin_profile_frame,
            text=f"Profile für {coin}:",
            bg="#2e2e2e",
            fg="#4caf50",
            font=("Arial", 12, "bold")
        ).pack(side=tk.LEFT, padx=10)
        
        coin_profile_var = tk.StringVar(value="Custom")
        
        coin_profile_combo = ttk.Combobox(
            coin_profile_frame,
            textvariable=coin_profile_var,
            values=["Profil 1: AGGRESSIV", "Profil 2: NEUTRAL", "Profil 3: KONSERVATIV"],
            state="readonly",
            width=30,
            font=("Arial", 11)
        )
        coin_profile_combo.pack(side=tk.LEFT, padx=10)
        
        def auto_update_on_change(event=None):
            """Auto-update settings when dropdown changes"""
            profile = coin_profile_var.get()
            if profile == "Custom":
                return
            
            profiles = {
                "Profil 1: AGGRESSIV": {
                    "baseLong60": 30.0, "baseLong240": 28.0,
                    "baseShort60": 82.0, "baseShort240": 78.0,
                    "sl_pct": 4.0, "tp_pct": 11.0, "atr_sl_factor": 3.2,
                    "use_ema200_filter": False, "use_macd_filter": False,
                    "use_atr_sl": True, "partial_exit_rsi": 52.0,
                    "partial_exit_frac": 0.5, "be_trigger_pct": 2.5,
                    "be_fee_buffer_pct": 0.1, "required_signals": 1
                },
                "Profil 2: NEUTRAL": {
                    "baseLong60": 36.0, "baseLong240": 33.0,
                    "baseShort60": 78.0, "baseShort240": 74.0,
                    "sl_pct": 3.3, "tp_pct": 8.5, "atr_sl_factor": 2.7,
                    "use_ema200_filter": True, "use_macd_filter": False,
                    "use_atr_sl": True, "partial_exit_rsi": 52.0,
                    "partial_exit_frac": 0.5, "be_trigger_pct": 2.0,
                    "be_fee_buffer_pct": 0.1, "required_signals": 1
                },
                "Profil 3: KONSERVATIV": {
                    "baseLong60": 40.0, "baseLong240": 37.0,
                    "baseShort60": 72.0, "baseShort240": 67.0,
                    "sl_pct": 2.9, "tp_pct": 6.75, "atr_sl_factor": 2.3,
                    "use_ema200_filter": True, "use_macd_filter": False,
                    "use_atr_sl": True, "partial_exit_rsi": 52.0,
                    "partial_exit_frac": 0.5, "be_trigger_pct": 2.0,
                    "be_fee_buffer_pct": 0.1, "required_signals": 1
                }
            }
            
            if profile in profiles:
                settings = profiles[profile]
                
                # CRITICAL FIX: Update config DIRECTLY!
                if "coin_overrides" not in self.config:
                    self.config["coin_overrides"] = {}
                
                config_data = settings.copy()
                config_data["bLong60"] = config_data["baseLong60"]
                config_data["bLong240"] = config_data["baseLong240"]
                config_data["bShort60"] = config_data["baseShort60"]
                config_data["bShort240"] = config_data["baseShort240"]
                
                self.config["coin_overrides"][coin] = config_data
                
                # Update widgets (they exist for this coin since it's visible)
                for key, value in settings.items():
                    widget_key = f"override_{coin}_{key}"
                    if widget_key in self.widgets:
                        if isinstance(value, bool):
                            self.widgets[widget_key].set(value)
                        else:
                            self.widgets[widget_key].set(str(value))
        
        # Bind auto-update to dropdown change
        coin_profile_combo.bind("<<ComboboxSelected>>", auto_update_on_change)
        
        ttk.Separator(scrollable, orient='horizontal').pack(fill=tk.X, padx=10, pady=10)
        
        
        overrides = self.config.get("coin_overrides", {})
        override = overrides.get(coin, {})
        
        # Settings
        settings = [
            ("Base Long 60:", "baseLong60", 42.0, "float"),
            ("Base Long 240:", "baseLong240", 42.0, "float"),
            ("Base Short 60:", "baseShort60", 58.0, "float"),
            ("Base Short 240:", "baseShort240", 58.0, "float"),
            ("SL %:", "sl_pct", 2.5, "float"),
            ("TP %:", "tp_pct", 6.0, "float"),
            ("Use EMA200 Filter:", "use_ema200_filter", True, "bool"),
            ("Use MACD Filter:", "use_macd_filter", False, "bool"),
            ("Use ATR SL:", "use_atr_sl", True, "bool"),
            ("ATR SL Factor:", "atr_sl_factor", 2.3, "float"),
            ("Partial Exit RSI:", "partial_exit_rsi", 52.0, "float"),
            ("Partial Exit Frac:", "partial_exit_frac", 0.5, "float"),
            ("BE Trigger %:", "be_trigger_pct", 2.0, "float"),
            ("BE Fee Buffer %:", "be_fee_buffer_pct", 0.1, "float"),
            ("Required Signals:", "required_signals", 1, "int")
        ]
        
        for label, key, default, dtype in settings:
            f = tk.Frame(scrollable, bg="#2e2e2e")
            f.pack(fill=tk.X, padx=10, pady=5)
            tk.Label(f, text=label, bg="#2e2e2e", fg="white", width=25, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
            
            widget_key = f"override_{coin}_{key}"
            
            if dtype == "bool":
                var = tk.BooleanVar(value=override.get(key, default))
                tk.Checkbutton(f, variable=var, bg="#2e2e2e", selectcolor="#1e1e1e").pack(side=tk.LEFT)
            else:
                var = tk.StringVar(value=str(override.get(key, default)))
                tk.Entry(f, textvariable=var, width=15, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
            
            self.widgets[widget_key] = var
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def build_profiles_tab(self, parent):
        """Tab 8: Profiles - ERWEITERT!"""
        canvas = tk.Canvas(parent, bg="#1e1e1e", highlightthickness=0)
        scrollbar = tk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg="#1e1e1e")
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        tk.Label(scrollable, text="Trading Profiles", font=("Arial", 14, "bold"), bg="#1e1e1e", fg="white").pack(pady=10)
        
        # Current Profile
        current_frame = tk.LabelFrame(scrollable, text="Aktuelles Profil", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
        current_frame.pack(fill=tk.X, padx=20, pady=10)
        
        current = tk.StringVar(value=self.config.get("aggression_profile", "Aggressiv"))
        self.widgets["aggression_profile"] = current
        
        for prof in ["Aggressiv", "Normal", "Konservativ"]:
            tk.Radiobutton(current_frame, text=prof, variable=current, value=prof, bg="#2e2e2e", fg="white", selectcolor="#1e1e1e", font=("Arial", 11)).pack(anchor="w", padx=10, pady=5)
        
        # Leverage
        lev_frame = tk.Frame(scrollable, bg="#1e1e1e")
        lev_frame.pack(fill=tk.X, padx=20, pady=10)
        tk.Label(lev_frame, text="Leverage:", bg="#1e1e1e", fg="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        lev_var = tk.StringVar(value=str(self.config.get("leverage", 3.0)))
        self.widgets["leverage"] = lev_var
        tk.Entry(lev_frame, textvariable=lev_var, width=10, bg="#2e2e2e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        # Profile Details - NEU!
        profiles = self.config.get("profiles", {})
        
        for profile_name in ["Aggressiv", "Normal", "Konservativ"]:
            profile_data = profiles.get(profile_name, {})
            
            prof_frame = tk.LabelFrame(scrollable, text=f"{profile_name} Profil Details", bg="#2e2e2e", fg="white", font=("Arial", 12, "bold"))
            prof_frame.pack(fill=tk.X, padx=20, pady=10)
            
            prof_settings = [
                ("RSI Offset 60:", "rsi_offset60", 0),
                ("RSI Offset 240:", "rsi_offset240", 0),
                ("Leverage:", "leverage", 2),
                ("Paper Trade USDT:", "paper_trade_usdt", 50)
            ]
            
            for label, key, default in prof_settings:
                f = tk.Frame(prof_frame, bg="#2e2e2e")
                f.pack(fill=tk.X, padx=10, pady=5)
                tk.Label(f, text=label, bg="#2e2e2e", fg="white", width=20, anchor="w", font=("Arial", 11)).pack(side=tk.LEFT)
                var = tk.StringVar(value=str(profile_data.get(key, default)))
                self.widgets[f"profile_{profile_name}_{key}"] = var
                tk.Entry(f, textvariable=var, width=10, bg="#1e1e1e", fg="white", insertbackground="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def apply_strategy_to_all(self):
        """Apply global strategy profile to ALL coins - DIRECT CONFIG UPDATE!"""
        profile = self.global_strategy_var.get()
        
        profiles = {
            "Profil 1: AGGRESSIV": {
                "baseLong60": 30.0, "baseLong240": 28.0,
                "baseShort60": 82.0, "baseShort240": 78.0,
                "sl_pct": 4.0, "tp_pct": 11.0, "atr_sl_factor": 3.2,
                "use_ema200_filter": False, "use_macd_filter": False,
                "use_atr_sl": True, "partial_exit_rsi": 52.0,
                "partial_exit_frac": 0.5, "be_trigger_pct": 2.5,
                "be_fee_buffer_pct": 0.1, "required_signals": 1
            },
            "Profil 2: NEUTRAL": {
                "baseLong60": 36.0, "baseLong240": 33.0,
                "baseShort60": 78.0, "baseShort240": 74.0,
                "sl_pct": 3.3, "tp_pct": 8.5, "atr_sl_factor": 2.7,
                "use_ema200_filter": True, "use_macd_filter": False,
                "use_atr_sl": True, "partial_exit_rsi": 52.0,
                "partial_exit_frac": 0.5, "be_trigger_pct": 2.0,
                "be_fee_buffer_pct": 0.1, "required_signals": 1
            },
            "Profil 3: KONSERVATIV": {
                "baseLong60": 40.0, "baseLong240": 37.0,
                "baseShort60": 72.0, "baseShort240": 67.0,
                "sl_pct": 2.9, "tp_pct": 6.75, "atr_sl_factor": 2.3,
                "use_ema200_filter": True, "use_macd_filter": False,
                "use_atr_sl": True, "partial_exit_rsi": 52.0,
                "partial_exit_frac": 0.5, "be_trigger_pct": 2.0,
                "be_fee_buffer_pct": 0.1, "required_signals": 1
            }
        }
        
        if profile not in profiles:
            messagebox.showerror("Error", f"Profile not found: {profile}")
            return
        
        settings = profiles[profile]
        msg = f"Apply {profile} to ALL 25 Coins?\n\n"
        msg += f"Long: {settings['baseLong60']}/{settings['baseLong240']}\n"
        msg += f"Short: {settings['baseShort60']}/{settings['baseShort240']}\n"
        msg += f"SL: {settings['sl_pct']}% | TP: {settings['tp_pct']}%"
        
        if not messagebox.askyesno("Confirm", msg):
            return
        
        # CRITICAL FIX: Update config DIRECTLY!
        if "coin_overrides" not in self.config:
            self.config["coin_overrides"] = {}
        
        for coin in ALL_COINS:
            data = settings.copy()
            
            # Add bLong/bShort fields
            data["bLong60"] = data["baseLong60"]
            data["bLong240"] = data["baseLong240"]
            data["bShort60"] = data["baseShort60"]
            data["bShort240"] = data["baseShort240"]
            
            # Update config
            self.config["coin_overrides"][coin] = data
            
            # Update widgets IF they exist
            for key, value in data.items():
                widget_key = f"override_{coin}_{key}"
                if widget_key in self.widgets:
                    if isinstance(value, bool):
                        self.widgets[widget_key].set(value)
                    else:
                        self.widgets[widget_key].set(str(value))
        
        messagebox.showinfo("Success", f"{profile} auf ALLE 25 Coins angewendet!\n✅ Config direkt aktualisiert\n\nJetzt SPEICHERN!")
    
    def load_optimized_2026(self):
        """Load OPTIMIZED 2026 preset with coin-specific values - DIRECT CONFIG UPDATE!"""
        if not messagebox.askyesno("Load OPTIMIZED 2026", 
            "Load OPTIMIZED 2026 Preset?\n\n✅ Coin-specific RSI values\n✅ Optimized SL/TP\n✅ Based on coin type & volatility\n\nThis will override ALL current settings!"):
            return
        
        optimized_data = {
            "BTCUSDT": {"baseLong60": 36, "baseLong240": 34, "baseShort60": 74, "baseShort240": 72, "sl_pct": 2.5, "tp_pct": 8.0, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "ETHUSDT": {"baseLong60": 42, "baseLong240": 40, "baseShort60": 72, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 8.0, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "BNBUSDT": {"baseLong60": 39, "baseLong240": 36, "baseShort60": 73, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "SOLUSDT": {"baseLong60": 52, "baseLong240": 49, "baseShort60": 69, "baseShort240": 66, "sl_pct": 3.0, "tp_pct": 9.0, "atr_sl_factor": 2.8, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 62, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "AVAXUSDT": {"baseLong60": 54, "baseLong240": 51, "baseShort60": 68, "baseShort240": 65, "sl_pct": 3.0, "tp_pct": 9.0, "atr_sl_factor": 2.8, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 62, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "DOGEUSDT": {"baseLong60": 57, "baseLong240": 54, "baseShort60": 65, "baseShort240": 62, "sl_pct": 3.5, "tp_pct": 10.0, "atr_sl_factor": 3.0, "use_ema200_filter": True, "use_macd_filter": False, "use_atr_sl": True, "partial_exit_rsi": 65, "partial_exit_frac": 0.5, "be_trigger_pct": 3.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "SHIBUSDT": {"baseLong60": 58, "baseLong240": 55, "baseShort60": 64, "baseShort240": 61, "sl_pct": 3.5, "tp_pct": 10.0, "atr_sl_factor": 3.0, "use_ema200_filter": True, "use_macd_filter": False, "use_atr_sl": True, "partial_exit_rsi": 65, "partial_exit_frac": 0.5, "be_trigger_pct": 3.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "ADAUSDT": {"baseLong60": 40, "baseLong240": 37, "baseShort60": 72, "baseShort240": 69, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "XRPUSDT": {"baseLong60": 39, "baseLong240": 36, "baseShort60": 73, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "DOTUSDT": {"baseLong60": 42, "baseLong240": 39, "baseShort60": 71, "baseShort240": 68, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "MATICUSDT": {"baseLong60": 45, "baseLong240": 42, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "LINKUSDT": {"baseLong60": 56, "baseLong240": 53, "baseShort60": 66, "baseShort240": 63, "sl_pct": 3.0, "tp_pct": 9.0, "atr_sl_factor": 2.8, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 62, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "LTCUSDT": {"baseLong60": 38, "baseLong240": 35, "baseShort60": 74, "baseShort240": 71, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "TRXUSDT": {"baseLong60": 44, "baseLong240": 41, "baseShort60": 71, "baseShort240": 68, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "NEARUSDT": {"baseLong60": 50, "baseLong240": 47, "baseShort60": 69, "baseShort240": 66, "sl_pct": 3.0, "tp_pct": 8.5, "atr_sl_factor": 2.7, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 61, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "OPUSDT": {"baseLong60": 46, "baseLong240": 43, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "TONUSDT": {"baseLong60": 49, "baseLong240": 46, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.5, "atr_sl_factor": 2.7, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 61, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "HBARUSDT": {"baseLong60": 51, "baseLong240": 48, "baseShort60": 69, "baseShort240": 66, "sl_pct": 3.0, "tp_pct": 8.5, "atr_sl_factor": 2.7, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 61, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "INJUSDT": {"baseLong60": 56, "baseLong240": 53, "baseShort60": 66, "baseShort240": 63, "sl_pct": 3.2, "tp_pct": 9.5, "atr_sl_factor": 2.9, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 62, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "SUIUSDT": {"baseLong60": 55, "baseLong240": 52, "baseShort60": 67, "baseShort240": 64, "sl_pct": 3.2, "tp_pct": 9.0, "atr_sl_factor": 2.9, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 62, "partial_exit_frac": 0.5, "be_trigger_pct": 2.5, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "XLMUSDT": {"baseLong60": 44, "baseLong240": 41, "baseShort60": 71, "baseShort240": 68, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "UNIUSDT": {"baseLong60": 46, "baseLong240": 43, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "BCHUSDT": {"baseLong60": 42, "baseLong240": 40, "baseShort60": 72, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 7.5, "atr_sl_factor": 2.5, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "ARBUSDT": {"baseLong60": 45, "baseLong240": 42, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
            "APTUSDT": {"baseLong60": 42, "baseLong240": 40, "baseShort60": 72, "baseShort240": 70, "sl_pct": 2.8, "tp_pct": 8.0, "atr_sl_factor": 2.6, "use_ema200_filter": True, "use_macd_filter": True, "use_atr_sl": True, "partial_exit_rsi": 60, "partial_exit_frac": 0.5, "be_trigger_pct": 2.0, "be_fee_buffer_pct": 0.1, "required_signals": 1},
        }
        
        # CRITICAL FIX: Update config DIRECTLY, not through widgets!
        # Widgets only exist for the currently visible coin!
        if "coin_overrides" not in self.config:
            self.config["coin_overrides"] = {}
        
        # Apply to all coins in CONFIG
        for coin in ALL_COINS:
            if coin in optimized_data:
                data = optimized_data[coin].copy()
                
                # Add bLong/bShort fields (required by system)
                data["bLong60"] = data["baseLong60"]
                data["bLong240"] = data["baseLong240"]
                data["bShort60"] = data["baseShort60"]
                data["bShort240"] = data["baseShort240"]
                
                # Update config
                self.config["coin_overrides"][coin] = data
                
                # Update widgets IF they exist (for currently visible coin)
                for key, value in data.items():
                    widget_key = f"override_{coin}_{key}"
                    if widget_key in self.widgets:
                        if isinstance(value, bool):
                            self.widgets[widget_key].set(value)
                        else:
                            self.widgets[widget_key].set(str(value))
                
                # Update table if exists
                if hasattr(self, 'complete_table_vars') and coin in self.complete_table_vars:
                    vars = self.complete_table_vars[coin]
                    vars["profile_var"].set("OPT2026")
                    
                    if "labels" in vars:
                        labels = vars["labels"]
                        for key in ["baseLong60", "baseLong240", "baseShort60", "baseShort240", "sl_pct", "tp_pct", "atr_sl_factor"]:
                            if key in labels and key in data:
                                fmt = "%.0f" if "Long" in key or "Short" in key else "%.1f"
                                labels[key].config(text=fmt % data[key])
                        
                        for key in ["use_ema200_filter", "use_macd_filter", "use_atr_sl"]:
                            if key in labels and key in data:
                                val = data[key]
                                labels[key].config(text="AN" if val else "AUS", fg="#4caf50" if val else "#ff5555")
        
        messagebox.showinfo("Success", "OPTIMIZED 2026 Preset loaded!\n\n✅ Coin-specific values applied\n✅ 25 Coins configured\n✅ Config direkt aktualisiert\n\nJetzt SPEICHERN!")
    
    def reload_config(self):
        """Reload config"""
        if messagebox.askyesno("Reload", "Config neu laden?\nNicht gespeicherte Änderungen gehen verloren!"):
            self.config = self.load_config()
            self.root.destroy()
            CompleteConfigEditor().run()
    
    def save_config(self):
        """Save config to JSON - 100% KOMPLETT!"""
        try:
            # Backup
            if CONFIG_FILE.exists():
                backup = Path(str(CONFIG_FILE) + ".bak")
                shutil.copy2(CONFIG_FILE, backup)
                print(f"[OK] Backup erstellt: {backup}")
            
            # Pionex Futures
            self.config["pionex_futures"] = {
                "enabled": self.widgets["pionex_futures_enabled"].get(),
                "cooldown_seconds": int(self.widgets["pionex_futures_cooldown"].get()),
                "send_on": {
                    "LONG": self.widgets["send_on_LONG"].get(),
                    "SHORT": self.widgets["send_on_SHORT"].get(),
                    "EXIT_LONG": self.widgets["send_on_EXIT_LONG"].get(),
                    "EXIT_SHORT": self.widgets["send_on_EXIT_SHORT"].get()
                }
            }
            
            # Pionex Bots
            if "pionex_futures_bots" not in self.config:
                self.config["pionex_futures_bots"] = {}
            for coin in ALL_COINS:
                self.config["pionex_futures_bots"][coin] = {
                    "enabled": self.widgets[f"pf_{coin}_enabled"].get(),
                    "url": self.widgets[f"pf_{coin}_url"].get(),
                    "signal_type": self.widgets[f"pf_{coin}_signal_type"].get()
                }
            
            # Coins
            if "coins" not in self.config:
                self.config["coins"] = {}
            for coin in ALL_COINS:
                if coin not in self.config["coins"]:
                    self.config["coins"][coin] = {"name": coin.replace("USDT", "")}
                self.config["coins"][coin]["enabled"] = self.widgets[f"coin_{coin}_enabled"].get()
            
            # Global
            self.config["mode"] = self.widgets["mode"].get()
            self.config["paper_mode"] = (self.widgets["mode"].get() == "paper")
            self.config["paper_start_balance_usdt"] = float(self.widgets["paper_start_balance_usdt"].get())
            self.config["paper_trade_usdt"] = float(self.widgets["paper_trade_usdt"].get())
            self.config["paper_fee_rate"] = float(self.widgets["paper_fee_rate"].get())
            self.config["kill_switch"] = self.widgets["kill_switch"].get()
            self.config["sound_enabled"] = self.widgets["sound_enabled"].get()
            self.config["allow_live_trading"] = self.widgets["allow_live_trading"].get()
            
            # System - NEU!
            self.config["use_coin_overrides"] = self.widgets["use_coin_overrides"].get()
            self.config["journal_file"] = self.widgets["journal_file"].get()
            self.config["window_maximize_on_open"] = self.widgets["window_maximize_on_open"].get()
            self.config["ui_price_interval_ms"] = int(self.widgets["ui_price_interval_ms"].get())
            
            # Backtest
            self.config["start_from_utc"] = self.widgets["start_from_utc"].get()
            for key in ["kline_limit_15m", "kline_limit_1h", "kline_limit_4h", "refresh_interval", "rest_fallback_interval", "rest_price_poll_s", "max_workers", "signal_cooldown_minutes", "sound_cooldown_minutes"]:
                if key in self.widgets:
                    self.config[key] = int(self.widgets[key].get())
            
            # Strategy
            self.config["use_adaptive_rsi"] = self.widgets["use_adaptive_rsi"].get()
            self.config["adaptive_strength"] = float(self.widgets["adaptive_strength"].get())
            self.config["rsi_len"] = int(self.widgets["rsi_len"].get())
            self.config["macd_fast"] = int(self.widgets["macd_fast"].get())
            self.config["macd_slow"] = int(self.widgets["macd_slow"].get())
            self.config["macd_signal"] = int(self.widgets["macd_signal"].get())
            self.config["use_atr_sl"] = self.widgets["use_atr_sl"].get()
            self.config["atr_sl_factor"] = float(self.widgets["atr_sl_factor"].get())
            self.config["use_atr_tp"] = self.widgets["use_atr_tp"].get()
            self.config["atr_tp_factor"] = float(self.widgets["atr_tp_factor"].get())
            self.config["atr_len"] = int(self.widgets["atr_len"].get())
            self.config["atr_sma_len"] = int(self.widgets["atr_sma_len"].get())
            
            # Chart
            for key in ["chart_show_ema", "chart_show_rsi", "chart_show_macd", "chart_show_volume", "chart_show_signal_text", "table_show_rsi_colors"]:
                self.config[key] = self.widgets[key].get()
            self.config["chart_max_signal_labels"] = int(self.widgets["chart_max_signal_labels"].get())
            self.config["chart_timeframe"] = self.widgets["chart_timeframe"].get()
            
            # Chart MA - NEU!
            self.config["chart_ma_mode"] = self.widgets["chart_ma_mode"].get()
            
            # Parse MA periods
            ma_periods_str = self.widgets["chart_ma_periods"].get()
            self.config["chart_ma_periods"] = [int(x.strip()) for x in ma_periods_str.split(",") if x.strip()]
            
            ma_enabled_str = self.widgets["chart_ma_enabled_periods"].get()
            self.config["chart_ma_enabled_periods"] = [int(x.strip()) for x in ma_enabled_str.split(",") if x.strip()]
            
            # Coin Overrides
            if "coin_overrides" not in self.config:
                self.config["coin_overrides"] = {}
            
            for coin in ALL_COINS:
                override = {}
                for key in ["baseLong60", "baseLong240", "baseShort60", "baseShort240", "sl_pct", "tp_pct", "atr_sl_factor", "partial_exit_rsi", "partial_exit_frac", "be_trigger_pct", "be_fee_buffer_pct"]:
                    widget_key = f"override_{coin}_{key}"
                    if widget_key in self.widgets:
                        override[key] = float(self.widgets[widget_key].get())
                
                for key in ["required_signals"]:
                    widget_key = f"override_{coin}_{key}"
                    if widget_key in self.widgets:
                        override[key] = int(self.widgets[widget_key].get())
                
                for key in ["use_ema200_filter", "use_macd_filter", "use_atr_sl"]:
                    widget_key = f"override_{coin}_{key}"
                    if widget_key in self.widgets:
                        override[key] = self.widgets[widget_key].get()
                
                # Copy bLong/bShort from base
                override["bLong60"] = override.get("baseLong60", 42.0)
                override["bLong240"] = override.get("baseLong240", 42.0)
                override["bShort60"] = override.get("baseShort60", 58.0)
                override["bShort240"] = override.get("baseShort240", 58.0)
                
                self.config["coin_overrides"][coin] = override
            
            # Profiles
            self.config["aggression_profile"] = self.widgets["aggression_profile"].get()
            self.config["leverage"] = float(self.widgets["leverage"].get())
            
            # Profile Details - NEU!
            if "profiles" not in self.config:
                self.config["profiles"] = {}
            
            for profile_name in ["Aggressiv", "Normal", "Konservativ"]:
                profile = {}
                for key in ["rsi_offset60", "rsi_offset240", "leverage", "paper_trade_usdt"]:
                    widget_key = f"profile_{profile_name}_{key}"
                    if widget_key in self.widgets:
                        val = self.widgets[widget_key].get()
                        if key == "paper_trade_usdt":
                            profile[key] = float(val) if val else 50
                        else:
                            profile[key] = int(val) if val else 0
                self.config["profiles"][profile_name] = profile
            
            # Save
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            
            print(f"[OK] Config gespeichert: {CONFIG_FILE}")
            
            self.status_label.config(text=f"✅ 100% Gespeichert: {datetime.now().strftime('%H:%M:%S')}", fg="#4caf50")
            messagebox.showinfo("Gespeichert", f"100% ALLE Felder gespeichert!\n\n{CONFIG_FILE.absolute()}\n\nBackup: {CONFIG_FILE}.bak")
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Speichern:\n{e}")
            self.status_label.config(text="❌ Fehler", fg="#ff5555")
            import traceback
            traceback.print_exc()
    
    def run(self):
        """Start GUI"""
        self.root.mainloop()


if __name__ == "__main__":
    print("=" * 60)
    print("TEMTO 100% COMPLETE CONFIG EDITOR v5.4.0")
    print("=" * 60)
    print("Starting...")
    app = CompleteConfigEditor()
    app.run()
