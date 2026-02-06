"""
Add Table Overview for all 25 coins with profile dropdowns
"""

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

# Find where the strategy profile frame ends (nach dem "Apply to ALL" button)
insert_point = None
for i in range(tab_start, len(lines)):
    if 'tk.Label(parent, text="Coin Overrides - Pro Coin' in lines[i]:
        insert_point = i
        break

if not insert_point:
    print("ERROR: Could not find insert point")
    exit(1)

# Erstelle die Tabellen-Übersicht
table_code = '''        
        # TABLE OVERVIEW - Alle 25 Coins auf einen Blick!
        table_overview_frame = tk.LabelFrame(parent, text="📊 Alle Coins Übersicht", bg="#2e2e2e", fg="#4caf50", font=("Arial", 12, "bold"))
        table_overview_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Canvas für Scrollbar
        table_canvas = tk.Canvas(table_overview_frame, bg="#2e2e2e", highlightthickness=0)
        table_scrollbar = tk.Scrollbar(table_overview_frame, orient=tk.VERTICAL, command=table_canvas.yview)
        table_scrollable = tk.Frame(table_canvas, bg="#2e2e2e")
        table_scrollable.bind("<Configure>", lambda e: table_canvas.configure(scrollregion=table_canvas.bbox("all")))
        table_canvas.create_window((0, 0), window=table_scrollable, anchor="nw")
        table_canvas.configure(yscrollcommand=table_scrollbar.set)
        
        # Header
        header_frame = tk.Frame(table_scrollable, bg="#3e3e3e")
        header_frame.pack(fill=tk.X, padx=5, pady=5)
        
        tk.Label(header_frame, text="Coin", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=10, anchor="w").pack(side=tk.LEFT, padx=2)
        tk.Label(header_frame, text="Profile", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=18, anchor="w").pack(side=tk.LEFT, padx=2)
        tk.Label(header_frame, text="L60", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=6).pack(side=tk.LEFT, padx=2)
        tk.Label(header_frame, text="L240", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=6).pack(side=tk.LEFT, padx=2)
        tk.Label(header_frame, text="S60", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=6).pack(side=tk.LEFT, padx=2)
        tk.Label(header_frame, text="S240", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=6).pack(side=tk.LEFT, padx=2)
        tk.Label(header_frame, text="SL%", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=6).pack(side=tk.LEFT, padx=2)
        tk.Label(header_frame, text="TP%", bg="#3e3e3e", fg="white", font=("Arial", 10, "bold"), width=6).pack(side=tk.LEFT, padx=2)
        
        # Profile mapping
        profiles_data = {
            "Profil 1: AGGRESSIV": {
                "baseLong60": 30.0, "baseLong240": 28.0,
                "baseShort60": 82.0, "baseShort240": 78.0,
                "sl_pct": 4.0, "tp_pct": 11.0
            },
            "Profil 2: NEUTRAL": {
                "baseLong60": 36.0, "baseLong240": 33.0,
                "baseShort60": 78.0, "baseShort240": 74.0,
                "sl_pct": 3.3, "tp_pct": 8.5
            },
            "Profil 3: KONSERVATIV": {
                "baseLong60": 40.0, "baseLong240": 37.0,
                "baseShort60": 72.0, "baseShort240": 67.0,
                "sl_pct": 2.9, "tp_pct": 6.75
            }
        }
        
        # Rows für alle 25 Coins
        self.coin_profile_vars = {}
        self.coin_value_labels = {}
        
        for coin in ALL_COINS:
            overrides = self.config.get("coin_overrides", {})
            override = overrides.get(coin, {})
            
            row = tk.Frame(table_scrollable, bg="#1e1e1e")
            row.pack(fill=tk.X, padx=5, pady=1)
            
            # Coin Name
            tk.Label(row, text=coin, bg="#1e1e1e", fg="white", width=10, anchor="w", font=("Arial", 9)).pack(side=tk.LEFT, padx=2)
            
            # Profile Dropdown
            profile_var = tk.StringVar(value="Custom")
            self.coin_profile_vars[coin] = profile_var
            
            # Detect current profile based on values
            current_l60 = override.get("baseLong60", 42.0)
            current_s60 = override.get("baseShort60", 58.0)
            for prof_name, prof_data in profiles_data.items():
                if abs(current_l60 - prof_data["baseLong60"]) < 0.1 and abs(current_s60 - prof_data["baseShort60"]) < 0.1:
                    profile_var.set(prof_name)
                    break
            
            profile_combo = ttk.Combobox(
                row,
                textvariable=profile_var,
                values=["Profil 1: AGGRESSIV", "Profil 2: NEUTRAL", "Profil 3: KONSERVATIV", "Custom"],
                state="readonly",
                width=16,
                font=("Arial", 8)
            )
            profile_combo.pack(side=tk.LEFT, padx=2)
            
            # Value Labels
            l60_label = tk.Label(row, text=str(override.get("baseLong60", 42.0)), bg="#1e1e1e", fg="white", width=6, font=("Arial", 9))
            l60_label.pack(side=tk.LEFT, padx=2)
            
            l240_label = tk.Label(row, text=str(override.get("baseLong240", 42.0)), bg="#1e1e1e", fg="white", width=6, font=("Arial", 9))
            l240_label.pack(side=tk.LEFT, padx=2)
            
            s60_label = tk.Label(row, text=str(override.get("baseShort60", 58.0)), bg="#1e1e1e", fg="white", width=6, font=("Arial", 9))
            s60_label.pack(side=tk.LEFT, padx=2)
            
            s240_label = tk.Label(row, text=str(override.get("baseShort240", 58.0)), bg="#1e1e1e", fg="white", width=6, font=("Arial", 9))
            s240_label.pack(side=tk.LEFT, padx=2)
            
            sl_label = tk.Label(row, text=str(override.get("sl_pct", 2.5)), bg="#1e1e1e", fg="white", width=6, font=("Arial", 9))
            sl_label.pack(side=tk.LEFT, padx=2)
            
            tp_label = tk.Label(row, text=str(override.get("tp_pct", 6.0)), bg="#1e1e1e", fg="white", width=6, font=("Arial", 9))
            tp_label.pack(side=tk.LEFT, padx=2)
            
            self.coin_value_labels[coin] = {
                "l60": l60_label, "l240": l240_label,
                "s60": s60_label, "s240": s240_label,
                "sl": sl_label, "tp": tp_label
            }
            
            # Auto-update on profile change
            def make_update_func(coin_name, labels, var):
                def update_values(event=None):
                    profile = var.get()
                    if profile == "Custom":
                        return
                    if profile in profiles_data:
                        data = profiles_data[profile]
                        labels["l60"].config(text=str(data["baseLong60"]))
                        labels["l240"].config(text=str(data["baseLong240"]))
                        labels["s60"].config(text=str(data["baseShort60"]))
                        labels["s240"].config(text=str(data["baseShort240"]))
                        labels["sl"].config(text=str(data["sl_pct"]))
                        labels["tp"].config(text=str(data["tp_pct"]))
                        
                        # Update widgets too
                        full_profile_data = {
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
                        
                        full_data = full_profile_data.get(profile, {})
                        for key, value in full_data.items():
                            widget_key = f"override_{coin_name}_{key}"
                            if widget_key in self.widgets:
                                if isinstance(value, bool):
                                    self.widgets[widget_key].set(value)
                                else:
                                    self.widgets[widget_key].set(str(value))
                
                return update_values
            
            update_func = make_update_func(coin, self.coin_value_labels[coin], profile_var)
            profile_combo.bind("<<ComboboxSelected>>", update_func)
        
        table_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        table_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Separator
        ttk.Separator(parent, orient='horizontal').pack(fill=tk.X, padx=20, pady=10)
        
'''

# Füge die Tabelle VOR dem "Coin Overrides" Label ein
lines.insert(insert_point, table_code)

# Write back
with open('config_editor.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("✅ Table Overview added!")
print("✅ All 25 coins visible at once!")
print("✅ Profile dropdown per coin!")
print("✅ Auto-update on change!")
