"""
TEMTO Trading Bot - Complete GUI System
Main Window + Settings Window für Webhook Configuration
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import json
import os
from pathlib import Path
from datetime import datetime
import threading
import time

# 25 COINS
ALL_COINS = [
    "ADAUSDT", "APTUSDT", "ARBUSDT", "AVAXUSDT", "BCHUSDT",
    "BNBUSDT", "BTCUSDT", "DOGEUSDT", "DOTUSDT", "ETHUSDT",
    "HBARUSDT", "INJUSDT", "LINKUSDT", "LTCUSDT", "MATICUSDT",
    "NEARUSDT", "OPUSDT", "SHIBUSDT", "SOLUSDT", "SUIUSDT",
    "TONUSDT", "TRXUSDT", "UNIUSDT", "XLMUSDT", "XRPUSDT"
]

# Settings File
SETTINGS_FILE = Path("config/webhook_settings.json")


class WebhookSettingsWindow:
    """
    Settings Window für Webhook Configuration
    Wie auf dem Bild: Pionex Futures Signal Listener
    """
    
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Pionex Futures – Signal Listener")
        self.window.geometry("1400x800")
        self.window.configure(bg="#1e1e1e")
        
        # Settings Storage
        self.settings = self.load_settings()
        
        # Build UI
        self.build_ui()
        
    def build_ui(self):
        """Build Complete Settings UI"""
        
        # Header Frame
        header_frame = tk.Frame(self.window, bg="#1e1e1e")
        header_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Title
        title_label = tk.Label(
            header_frame,
            text="Pionex Futures Signal Listener (Webhook)",
            font=("Arial", 14, "bold"),
            bg="#1e1e1e",
            fg="white"
        )
        title_label.pack(side=tk.LEFT)
        
        # Send Active Checkbox
        self.send_active_var = tk.BooleanVar(value=self.settings.get("send_active", True))
        send_check = tk.Checkbutton(
            header_frame,
            text="Senden aktiviert",
            variable=self.send_active_var,
            bg="#1e1e1e",
            fg="white",
            selectcolor="#2e2e2e",
            font=("Arial", 10)
        )
        send_check.pack(side=tk.LEFT, padx=20)
        
        # Cooldown
        cooldown_label = tk.Label(
            header_frame,
            text="Cooldown (Sek):",
            bg="#1e1e1e",
            fg="white",
            font=("Arial", 10)
        )
        cooldown_label.pack(side=tk.LEFT, padx=(20, 5))
        
        self.cooldown_var = tk.StringVar(value=str(self.settings.get("cooldown_sec", 5)))
        cooldown_entry = tk.Entry(
            header_frame,
            textvariable=self.cooldown_var,
            width=5,
            bg="#2e2e2e",
            fg="white",
            insertbackground="white"
        )
        cooldown_entry.pack(side=tk.LEFT)
        
        # Table Frame with Scrollbar
        table_frame = tk.Frame(self.window, bg="#1e1e1e")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Canvas for Scrolling
        canvas = tk.Canvas(table_frame, bg="#1e1e1e", highlightthickness=0)
        scrollbar = tk.Scrollbar(table_frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#1e1e1e")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Table Header
        header_row = tk.Frame(scrollable_frame, bg="#2e2e2e")
        header_row.pack(fill=tk.X, padx=5, pady=5)
        
        headers = [
            ("Coin", 100),
            ("Show", 50),
            ("Bot", 50),
            ("Webhook URL (token=...)", 600),
            ("signal_type UUID", 400)
        ]
        
        for text, width in headers:
            label = tk.Label(
                header_row,
                text=text,
                bg="#2e2e2e",
                fg="white",
                font=("Arial", 10, "bold"),
                width=width // 7,
                anchor="w"
            )
            label.pack(side=tk.LEFT, padx=2)
        
        # Coin Rows
        self.coin_widgets = {}
        
        for coin in ALL_COINS:
            self.create_coin_row(scrollable_frame, coin)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Buttons Frame
        button_frame = tk.Frame(self.window, bg="#1e1e1e")
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Close Button
        close_btn = tk.Button(
            button_frame,
            text="Schließen",
            command=self.window.destroy,
            bg="#4e4e4e",
            fg="white",
            font=("Arial", 10),
            width=15
        )
        close_btn.pack(side=tk.LEFT, padx=5)
        
        # Save Button
        save_btn = tk.Button(
            button_frame,
            text="Speichern",
            command=self.save_settings,
            bg="#4caf50",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15
        )
        save_btn.pack(side=tk.RIGHT, padx=5)
        
    def create_coin_row(self, parent, coin):
        """Create row for one coin"""
        
        row = tk.Frame(parent, bg="#1e1e1e")
        row.pack(fill=tk.X, padx=5, pady=2)
        
        # Get saved settings for this coin
        coin_settings = self.settings.get("coins", {}).get(coin, {})
        
        # Coin Label
        coin_label = tk.Label(
            row,
            text=coin,
            bg="#1e1e1e",
            fg="white",
            font=("Arial", 10),
            width=12,
            anchor="w"
        )
        coin_label.pack(side=tk.LEFT, padx=2)
        
        # Show Checkbox
        show_var = tk.BooleanVar(value=coin_settings.get("show", False))
        show_check = tk.Checkbutton(
            row,
            variable=show_var,
            bg="#1e1e1e",
            selectcolor="#2e2e2e"
        )
        show_check.pack(side=tk.LEFT, padx=15)
        
        # Bot Checkbox
        bot_var = tk.BooleanVar(value=coin_settings.get("bot", False))
        bot_check = tk.Checkbutton(
            row,
            variable=bot_var,
            bg="#1e1e1e",
            selectcolor="#2e2e2e"
        )
        bot_check.pack(side=tk.LEFT, padx=15)
        
        # Webhook URL Entry
        webhook_var = tk.StringVar(value=coin_settings.get("webhook_url", ""))
        webhook_entry = tk.Entry(
            row,
            textvariable=webhook_var,
            width=70,
            bg="#2e2e2e",
            fg="white",
            insertbackground="white"
        )
        webhook_entry.pack(side=tk.LEFT, padx=5)
        
        # Signal Type UUID Entry
        uuid_var = tk.StringVar(value=coin_settings.get("signal_uuid", ""))
        uuid_entry = tk.Entry(
            row,
            textvariable=uuid_var,
            width=50,
            bg="#2e2e2e",
            fg="white",
            insertbackground="white"
        )
        uuid_entry.pack(side=tk.LEFT, padx=5)
        
        # Store widget references
        self.coin_widgets[coin] = {
            "show": show_var,
            "bot": bot_var,
            "webhook_url": webhook_var,
            "signal_uuid": uuid_var
        }
    
    def load_settings(self):
        """Load settings from JSON file"""
        try:
            if SETTINGS_FILE.exists():
                with open(SETTINGS_FILE, "r") as f:
                    return json.load(f)
        except Exception as e:
            print(f"[WARNING] Could not load settings: {e}")
        
        # Default settings
        return {
            "send_active": True,
            "cooldown_sec": 5,
            "coins": {}
        }
    
    def save_settings(self):
        """Save settings to JSON file"""
        try:
            # Ensure config dir exists
            SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
            
            # Build settings dict
            settings = {
                "send_active": self.send_active_var.get(),
                "cooldown_sec": int(self.cooldown_var.get()) if self.cooldown_var.get().isdigit() else 5,
                "coins": {}
            }
            
            # Collect all coin settings
            for coin, widgets in self.coin_widgets.items():
                settings["coins"][coin] = {
                    "show": widgets["show"].get(),
                    "bot": widgets["bot"].get(),
                    "webhook_url": widgets["webhook_url"].get(),
                    "signal_uuid": widgets["signal_uuid"].get()
                }
            
            # Save to file
            with open(SETTINGS_FILE, "w") as f:
                json.dump(settings, f, indent=2)
            
            messagebox.showinfo("Gespeichert", "Webhook-Einstellungen wurden gespeichert!")
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Speichern: {e}")


class MainTradingWindow:
    """
    Main Trading Window
    """
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("TEMTO Trading Bot - Complete System")
        self.root.geometry("1200x700")
        self.root.configure(bg="#1e1e1e")
        
        # State
        self.is_running = False
        self.bot_thread = None
        
        # Build UI
        self.build_ui()
        
    def build_ui(self):
        """Build Main UI"""
        
        # Menu Bar
        menubar = tk.Menu(self.root, bg="#2e2e2e", fg="white")
        self.root.config(menu=menubar)
        
        # Settings Menu
        settings_menu = tk.Menu(menubar, tearoff=0, bg="#2e2e2e", fg="white")
        menubar.add_cascade(label="Einstellungen", menu=settings_menu)
        settings_menu.add_command(label="Webhook Einstellungen", command=self.open_webhook_settings)
        settings_menu.add_separator()
        settings_menu.add_command(label="Beenden", command=self.root.quit)
        
        # Header
        header_frame = tk.Frame(self.root, bg="#2e2e2e", height=80)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        title = tk.Label(
            header_frame,
            text="🚀 TEMTO TRADING BOT",
            font=("Arial", 20, "bold"),
            bg="#2e2e2e",
            fg="white"
        )
        title.pack(pady=20)
        
        # Control Frame
        control_frame = tk.Frame(self.root, bg="#1e1e1e")
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Start Button
        self.start_btn = tk.Button(
            control_frame,
            text="▶ START BOT",
            command=self.start_bot,
            bg="#4caf50",
            fg="white",
            font=("Arial", 12, "bold"),
            width=15,
            height=2
        )
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        # Stop Button
        self.stop_btn = tk.Button(
            control_frame,
            text="⏸ STOP BOT",
            command=self.stop_bot,
            bg="#f44336",
            fg="white",
            font=("Arial", 12, "bold"),
            width=15,
            height=2,
            state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        # Settings Button
        settings_btn = tk.Button(
            control_frame,
            text="⚙ WEBHOOK EINSTELLUNGEN",
            command=self.open_webhook_settings,
            bg="#2196f3",
            fg="white",
            font=("Arial", 12, "bold"),
            width=25,
            height=2
        )
        settings_btn.pack(side=tk.LEFT, padx=5)
        
        # Status Label
        self.status_label = tk.Label(
            control_frame,
            text="Status: Gestoppt",
            font=("Arial", 12),
            bg="#1e1e1e",
            fg="#ff9800"
        )
        self.status_label.pack(side=tk.RIGHT, padx=20)
        
        # Info Frame
        info_frame = tk.Frame(self.root, bg="#1e1e1e")
        info_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Left Panel - Statistics
        stats_frame = tk.LabelFrame(
            info_frame,
            text="Statistiken",
            bg="#2e2e2e",
            fg="white",
            font=("Arial", 12, "bold")
        )
        stats_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # Stats Labels
        self.balance_label = tk.Label(
            stats_frame,
            text="Balance: $1000.00",
            bg="#2e2e2e",
            fg="#4caf50",
            font=("Arial", 14, "bold")
        )
        self.balance_label.pack(pady=10)
        
        self.pnl_label = tk.Label(
            stats_frame,
            text="P&L: $0.00 (0.00%)",
            bg="#2e2e2e",
            fg="white",
            font=("Arial", 12)
        )
        self.pnl_label.pack(pady=5)
        
        self.positions_label = tk.Label(
            stats_frame,
            text="Offene Positionen: 0",
            bg="#2e2e2e",
            fg="white",
            font=("Arial", 12)
        )
        self.positions_label.pack(pady=5)
        
        self.trades_label = tk.Label(
            stats_frame,
            text="Trades heute: 0",
            bg="#2e2e2e",
            fg="white",
            font=("Arial", 12)
        )
        self.trades_label.pack(pady=5)
        
        self.signals_label = tk.Label(
            stats_frame,
            text="Signals gesendet: 0",
            bg="#2e2e2e",
            fg="white",
            font=("Arial", 12)
        )
        self.signals_label.pack(pady=5)
        
        # Right Panel - Logs
        log_frame = tk.LabelFrame(
            info_frame,
            text="Live Logs",
            bg="#2e2e2e",
            fg="white",
            font=("Arial", 12, "bold")
        )
        log_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        # Log Text Widget
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            bg="#1e1e1e",
            fg="#00ff00",
            font=("Courier", 10),
            height=20
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Bottom Frame - Active Coins
        bottom_frame = tk.LabelFrame(
            self.root,
            text="Aktive Coins",
            bg="#2e2e2e",
            fg="white",
            font=("Arial", 12, "bold")
        )
        bottom_frame.pack(fill=tk.X, padx=20, pady=(0, 20))
        
        self.active_coins_label = tk.Label(
            bottom_frame,
            text="Keine aktiven Coins (Webhook Einstellungen öffnen)",
            bg="#2e2e2e",
            fg="#ff9800",
            font=("Arial", 10)
        )
        self.active_coins_label.pack(pady=10)
        
        # Initial log
        self.log("TEMTO Trading Bot gestartet")
        self.log("Öffne 'Webhook Einstellungen' um Coins zu konfigurieren")
        
    def log(self, message):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        
    def open_webhook_settings(self):
        """Open webhook settings window"""
        WebhookSettingsWindow(self.root)
        
    def start_bot(self):
        """Start bot"""
        if self.is_running:
            return
            
        self.is_running = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_label.config(text="Status: Läuft", fg="#4caf50")
        
        self.log("Bot gestartet!")
        
        # Start bot thread
        self.bot_thread = threading.Thread(target=self.bot_loop, daemon=True)
        self.bot_thread.start()
        
    def stop_bot(self):
        """Stop bot"""
        if not self.is_running:
            return
            
        self.is_running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_label.config(text="Status: Gestoppt", fg="#ff9800")
        
        self.log("Bot gestoppt!")
        
    def bot_loop(self):
        """Bot main loop"""
        cycle = 0
        signals_sent = 0
        
        while self.is_running:
            cycle += 1
            
            # Load current settings
            try:
                with open(SETTINGS_FILE, "r") as f:
                    settings = json.load(f)
            except:
                settings = {"coins": {}, "cooldown_sec": 5}
            
            # Get active coins (bot=True)
            active_coins = [
                coin for coin, cfg in settings.get("coins", {}).items()
                if cfg.get("bot", False)
            ]
            
            # Update UI
            if active_coins:
                coins_text = ", ".join(active_coins[:10])
                if len(active_coins) > 10:
                    coins_text += f" +{len(active_coins)-10} mehr"
                self.active_coins_label.config(
                    text=f"Aktive Coins ({len(active_coins)}): {coins_text}",
                    fg="#4caf50"
                )
            else:
                self.active_coins_label.config(
                    text="Keine aktiven Coins (Webhook Einstellungen öffnen)",
                    fg="#ff9800"
                )
            
            # Log cycle
            self.log(f"Cycle {cycle}: {len(active_coins)} aktive Coins")
            
            # Simulate sending signals for active coins
            if active_coins and settings.get("send_active", False):
                for coin in active_coins:
                    coin_cfg = settings["coins"][coin]
                    webhook_url = coin_cfg.get("webhook_url", "")
                    
                    if webhook_url:
                        self.log(f"  → Signal für {coin} gesendet (Webhook)")
                        signals_sent += 1
                        self.signals_label.config(text=f"Signals gesendet: {signals_sent}")
            
            # Wait cooldown
            cooldown = settings.get("cooldown_sec", 5)
            time.sleep(cooldown)
        
        self.log("Bot-Loop beendet")
    
    def run(self):
        """Start GUI"""
        self.root.mainloop()


# Main Entry Point
if __name__ == "__main__":
    app = MainTradingWindow()
    app.run()
