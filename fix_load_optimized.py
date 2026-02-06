"""
FIX: load_optimized_2026 muss direkt die Config ändern!
Nicht über Widgets, weil Widgets nur für den aktiven Coin existieren!
"""

with open('config_editor.py', 'r', encoding='utf-8') as f:
    code = f.read()

# Finde die load_optimized_2026 Methode und ersetze sie komplett
old_method_start = '    def load_optimized_2026(self):'
old_method_end = '        messagebox.showinfo("Success", "OPTIMIZED 2026 Preset loaded!\\n\\n✅ Coin-specific values applied\\n✅ 25 Coins configured\\n\\nJetzt SPEICHERN!")'

start_idx = code.find(old_method_start)
end_idx = code.find(old_method_end) + len(old_method_end)

new_method = '''    def load_optimized_2026(self):
        """Load OPTIMIZED 2026 preset with coin-specific values - DIRECT CONFIG UPDATE!"""
        if not messagebox.askyesno("Load OPTIMIZED 2026", 
            "Load OPTIMIZED 2026 Preset?\\n\\n✅ Coin-specific RSI values\\n✅ Optimized SL/TP\\n✅ Based on coin type & volatility\\n\\nThis will override ALL current settings!"):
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
        
        messagebox.showinfo("Success", "OPTIMIZED 2026 Preset loaded!\\n\\n✅ Coin-specific values applied\\n✅ 25 Coins configured\\n✅ Config direkt aktualisiert\\n\\nJetzt SPEICHERN!")'''

code = code[:start_idx] + new_method + code[end_idx:]

with open('config_editor.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("✅ CRITICAL FIX applied!")
print("✅ load_optimized_2026 now updates config DIRECTLY!")
print("✅ No longer depends on widgets!")
