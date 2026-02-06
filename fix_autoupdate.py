"""
Fix: Auto-update settings when profile dropdown changes
"""

with open('config_editor.py', 'r', encoding='utf-8') as f:
    code = f.read()

# Find the per-coin profile selector in build_override_editor
# Replace it with auto-updating version

old_percoin_selector = '''        coin_profile_combo = ttk.Combobox(
            coin_profile_frame,
            textvariable=coin_profile_var,
            values=["Profil 1: AGGRESSIV", "Profil 2: NEUTRAL", "Profil 3: KONSERVATIV"],
            state="readonly",
            width=30,
            font=("Arial", 11)
        )
        coin_profile_combo.pack(side=tk.LEFT, padx=10)
        
        def apply_to_this_coin():'''

new_percoin_selector = '''        coin_profile_combo = ttk.Combobox(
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
                for key, value in settings.items():
                    widget_key = f"override_{coin}_{key}"
                    if widget_key in self.widgets:
                        if isinstance(value, bool):
                            self.widgets[widget_key].set(value)
                        else:
                            self.widgets[widget_key].set(str(value))
        
        # Bind auto-update to dropdown change
        coin_profile_combo.bind("<<ComboboxSelected>>", auto_update_on_change)
        
        def apply_to_this_coin():'''

code = code.replace(old_percoin_selector, new_percoin_selector)

# Remove or change the apply button text to indicate it's optional
old_button_text = '''        tk.Button(
            coin_profile_frame,
            text="Apply to THIS Coin",
            command=apply_to_this_coin,
            bg="#4caf50",
            fg="white",
            font=("Arial", 11, "bold"),
            width=20
        ).pack(side=tk.LEFT, padx=10)'''

new_button_text = '''        tk.Label(
            coin_profile_frame,
            text="← Werte ändern sich automatisch!",
            bg="#2e2e2e",
            fg="#4caf50",
            font=("Arial", 10, "italic")
        ).pack(side=tk.LEFT, padx=10)'''

code = code.replace(old_button_text, new_button_text)

# Write back
with open('config_editor.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("✅ Auto-update on dropdown change implemented!")
print("✅ Live preview activated!")
print("✅ No Apply button needed!")
