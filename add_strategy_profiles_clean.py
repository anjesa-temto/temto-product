"""
Script to add Strategy Profiles to the working config editor
"""

import re

# Read the working base
with open('config_editor.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find build_coin_overrides_tab
tab_start = None
for i, line in enumerate(lines):
    if 'def build_coin_overrides_tab(self, parent):' in line:
        tab_start = i
        break

if not tab_start:
    print("ERROR: Could not find build_coin_overrides_tab")
    exit(1)

# Find the first tk.Label after the function definition
first_label = None
for i in range(tab_start + 1, len(lines)):
    if 'tk.Label(parent, text="Coin Overrides' in lines[i]:
        first_label = i
        break

if not first_label:
    print("ERROR: Could not find first label")
    exit(1)

# Insert Strategy Profile selector BEFORE the first label
strategy_selector = '''        # Strategy Profile Selector - Apply to ALL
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
        
'''

lines.insert(first_label, strategy_selector)

# Now find build_override_editor and enhance it with per-coin selector
override_start = None
for i, line in enumerate(lines):
    if 'def build_override_editor(self, coin):' in line:
        override_start = i
        break

if not override_start:
    print("ERROR: Could not find build_override_editor")
    exit(1)

# Find where scrollable frame is created
scrollable_marker = None
for i in range(override_start, len(lines)):
    if 'scrollable = tk.Frame(canvas, bg="#2e2e2e")' in lines[i]:
        scrollable_marker = i
        break

if not scrollable_marker:
    print("ERROR: Could not find scrollable marker")
    exit(1)

# Insert per-coin profile selector AFTER scrollable frame is created
percoin_selector = '''        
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
        
        def apply_to_this_coin():
            profile = coin_profile_var.get()
            if profile == "Custom":
                messagebox.showinfo("Info", "Bitte wähle ein Profil aus!")
                return
            
            profiles = {
                "Profil 1: AGGRESSIV": {
                    "baseLong60": 30.0, "baseLong240": 28.0,
                    "baseShort60": 82.0, "baseShort240": 78.0,
                    "sl_pct": 4.0, "tp_pct": 11.0, "atr_sl_factor": 3.2,
                    "use_ema200_filter": False, "use_macd_filter": False,
                    "use_atr_sl": True
                },
                "Profil 2: NEUTRAL": {
                    "baseLong60": 36.0, "baseLong240": 33.0,
                    "baseShort60": 78.0, "baseShort240": 74.0,
                    "sl_pct": 3.3, "tp_pct": 8.5, "atr_sl_factor": 2.7,
                    "use_ema200_filter": True, "use_macd_filter": False,
                    "use_atr_sl": True
                },
                "Profil 3: KONSERVATIV": {
                    "baseLong60": 40.0, "baseLong240": 37.0,
                    "baseShort60": 72.0, "baseShort240": 67.0,
                    "sl_pct": 2.9, "tp_pct": 6.75, "atr_sl_factor": 2.3,
                    "use_ema200_filter": True, "use_macd_filter": False,
                    "use_atr_sl": True
                }
            }
            
            settings = profiles[profile]
            for key, value in settings.items():
                widget_key = f"override_{coin}_{key}"
                if widget_key in self.widgets:
                    if isinstance(value, bool):
                        self.widgets[widget_key].set(value)
                    else:
                        self.widgets[widget_key].set(str(value))
            
            self.build_override_editor(coin)
            messagebox.showinfo("Success", f"{profile} auf {coin} angewendet!")
        
        tk.Button(
            coin_profile_frame,
            text="Apply to THIS Coin",
            command=apply_to_this_coin,
            bg="#4caf50",
            fg="white",
            font=("Arial", 11, "bold"),
            width=20
        ).pack(side=tk.LEFT, padx=10)
        
        # Separator
        ttk.Separator(scrollable, orient='horizontal').pack(fill=tk.X, padx=10, pady=10)
        
'''

lines.insert(scrollable_marker + 4, percoin_selector)

# Add apply_strategy_to_all method before reload_config
reload_idx = None
for i, line in enumerate(lines):
    if 'def reload_config(self):' in line:
        reload_idx = i
        break

if not reload_idx:
    print("ERROR: Could not find reload_config")
    exit(1)

apply_method = '''    def apply_strategy_to_all(self):
        """Apply selected strategy profile to ALL 25 coins"""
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
        msg = f"Apply {profile} to ALL 25 Coins?\\n\\n"
        msg += f"Long: {settings['baseLong60']}/{settings['baseLong240']}\\n"
        msg += f"Short: {settings['baseShort60']}/{settings['baseShort240']}\\n"
        msg += f"SL: {settings['sl_pct']}% | TP: {settings['tp_pct']}%"
        
        if not messagebox.askyesno("Confirm", msg):
            return
        
        for coin in ALL_COINS:
            for key, value in settings.items():
                widget_key = f"override_{coin}_{key}"
                if widget_key in self.widgets:
                    if isinstance(value, bool):
                        self.widgets[widget_key].set(value)
                    else:
                        self.widgets[widget_key].set(str(value))
        
        messagebox.showinfo("Success", f"{profile} auf ALLE 25 Coins angewendet!\\n\\nJetzt SPEICHERN!")
    
'''

lines.insert(reload_idx, apply_method)

# Write back
with open('config_editor.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("✅ Strategy Profiles successfully added!")
print("✅ Apply to ALL: added")
print("✅ Per-Coin selector: added")
print("✅ All methods implemented")
