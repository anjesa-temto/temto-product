"""
FIX: apply_strategy_to_all muss auch direkt die Config ändern!
"""

with open('config_editor.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Finde apply_strategy_to_all
start_line = None
for i, line in enumerate(lines):
    if 'def apply_strategy_to_all(self):' in line:
        start_line = i
        break

if not start_line:
    print("ERROR: apply_strategy_to_all not found")
    exit(1)

# Finde das Ende (nächste Methode)
end_line = None
for i in range(start_line + 1, len(lines)):
    if lines[i].startswith('    def '):
        end_line = i
        break

# Ersetze die Methode
new_method_lines = '''    def apply_strategy_to_all(self):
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
        msg = f"Apply {profile} to ALL 25 Coins?\\n\\n"
        msg += f"Long: {settings['baseLong60']}/{settings['baseLong240']}\\n"
        msg += f"Short: {settings['baseShort60']}/{settings['baseShort240']}\\n"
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
        
        messagebox.showinfo("Success", f"{profile} auf ALLE 25 Coins angewendet!\\n✅ Config direkt aktualisiert\\n\\nJetzt SPEICHERN!")
    
'''

lines = lines[:start_line] + [new_method_lines] + lines[end_line:]

with open('config_editor.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("✅ apply_strategy_to_all FIXED!")
