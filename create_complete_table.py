"""
Replace table with COMPLETE overview showing ALL fields
"""

with open('config_editor.py', 'r', encoding='utf-8') as f:
    code = f.read()

# Find and remove old table
start_marker = "# TABLE OVERVIEW - Alle 25 Coins auf einen Blick!"
end_marker = "# Separator\n        ttk.Separator(parent, orient='horizontal').pack(fill=tk.X, padx=20, pady=10)"

start_idx = code.find(start_marker)
if start_idx == -1:
    print("ERROR: Table not found")
    exit(1)

end_idx = code.find(end_marker, start_idx)
if end_idx == -1:
    print("ERROR: End marker not found")
    exit(1)

# Remove old table
code = code[:start_idx] + code[end_idx + len(end_marker):]

# Find where to insert new complete table
insert_marker = '        tk.Label(parent, text="Coin Overrides - Pro Coin SL/TP Einstellungen"'
insert_idx = code.find(insert_marker)

if insert_idx == -1:
    print("ERROR: Insert point not found")
    exit(1)

# NEW COMPLETE TABLE
new_table = '''        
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
                    
                    # Update widgets too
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
        
'''

# Insert new table
code = code[:insert_idx] + new_table + code[insert_idx:]

with open('config_editor.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("✅ Complete overview table created!")
print("✅ ALL fields visible!")
print("✅ Checkboxes as AN/AUS text!")
print("✅ Horizontal + Vertical scrolling!")
