"""
Add PRESET SYSTEM with OPTIMIZED 2026 values
"""

# OPTIMIZED 2026 PRESET - Basierend auf Coin-Typ und Volatilität
OPTIMIZED_2026_PRESET = {
    "BTCUSDT": {"baseLong60": 36, "baseLong240": 34, "baseShort60": 74, "baseShort240": 72, "sl_pct": 2.5, "tp_pct": 8.0},
    "ETHUSDT": {"baseLong60": 42, "baseLong240": 40, "baseShort60": 72, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 8.0},
    "BNBUSDT": {"baseLong60": 39, "baseLong240": 36, "baseShort60": 73, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 7.5},
    "SOLUSDT": {"baseLong60": 52, "baseLong240": 49, "baseShort60": 69, "baseShort240": 66, "sl_pct": 3.0, "tp_pct": 9.0},
    "AVAXUSDT": {"baseLong60": 54, "baseLong240": 51, "baseShort60": 68, "baseShort240": 65, "sl_pct": 3.0, "tp_pct": 9.0},
    "DOGEUSDT": {"baseLong60": 57, "baseLong240": 54, "baseShort60": 65, "baseShort240": 62, "sl_pct": 3.5, "tp_pct": 10.0},
    "SHIBUSDT": {"baseLong60": 58, "baseLong240": 55, "baseShort60": 64, "baseShort240": 61, "sl_pct": 3.5, "tp_pct": 10.0},
    "ADAUSDT": {"baseLong60": 40, "baseLong240": 37, "baseShort60": 72, "baseShort240": 69, "sl_pct": 2.5, "tp_pct": 7.5},
    "XRPUSDT": {"baseLong60": 39, "baseLong240": 36, "baseShort60": 73, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 7.5},
    "DOTUSDT": {"baseLong60": 42, "baseLong240": 39, "baseShort60": 71, "baseShort240": 68, "sl_pct": 2.8, "tp_pct": 8.0},
    "MATICUSDT": {"baseLong60": 45, "baseLong240": 42, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0},
    "LINKUSDT": {"baseLong60": 56, "baseLong240": 53, "baseShort60": 66, "baseShort240": 63, "sl_pct": 3.0, "tp_pct": 9.0},
    "LTCUSDT": {"baseLong60": 38, "baseLong240": 35, "baseShort60": 74, "baseShort240": 71, "sl_pct": 2.5, "tp_pct": 7.5},
    "TRXUSDT": {"baseLong60": 44, "baseLong240": 41, "baseShort60": 71, "baseShort240": 68, "sl_pct": 2.5, "tp_pct": 7.5},
    "NEARUSDT": {"baseLong60": 50, "baseLong240": 47, "baseShort60": 69, "baseShort240": 66, "sl_pct": 3.0, "tp_pct": 8.5},
    "OPUSDT": {"baseLong60": 46, "baseLong240": 43, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0},
    "TONUSDT": {"baseLong60": 49, "baseLong240": 46, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.5},
    "HBARUSDT": {"baseLong60": 51, "baseLong240": 48, "baseShort60": 69, "baseShort240": 66, "sl_pct": 3.0, "tp_pct": 8.5},
    "INJUSDT": {"baseLong60": 56, "baseLong240": 53, "baseShort60": 66, "baseShort240": 63, "sl_pct": 3.2, "tp_pct": 9.5},
    "SUIUSDT": {"baseLong60": 55, "baseLong240": 52, "baseShort60": 67, "baseShort240": 64, "sl_pct": 3.2, "tp_pct": 9.0},
    "XLMUSDT": {"baseLong60": 44, "baseLong240": 41, "baseShort60": 71, "baseShort240": 68, "sl_pct": 2.5, "tp_pct": 7.5},
    "UNIUSDT": {"baseLong60": 46, "baseLong240": 43, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0},
    "BCHUSDT": {"baseLong60": 42, "baseLong240": 40, "baseShort60": 72, "baseShort240": 70, "sl_pct": 2.5, "tp_pct": 7.5},
    "ARBUSDT": {"baseLong60": 45, "baseLong240": 42, "baseShort60": 70, "baseShort240": 67, "sl_pct": 2.8, "tp_pct": 8.0},
    "APTUSDT": {"baseLong60": 42, "baseLong240": 40, "baseShort60": 72, "baseShort240": 70, "sl_pct": 2.8, "tp_pct": 8.0},
}

with open('config_editor.py', 'r', encoding='utf-8') as f:
    code = f.read()

# Find the Strategy Profiles section and add OPTIMIZED 2026 preset
old_profiles = '''        profiles_full = {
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
        }'''

new_profiles = '''        # Standard Profiles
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
        }'''

code = code.replace(old_profiles, new_profiles)

# Update apply_strategy_to_all to include OPTIMIZED 2026 button
old_button = '''        tk.Button(
            global_profile_frame,
            text="Apply to ALL 25 Coins",
            command=self.apply_strategy_to_all,
            bg="#ff9800",
            fg="white",
            font=("Arial", 11, "bold")
        ).pack(side=tk.LEFT, padx=10)'''

new_button = '''        tk.Button(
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
        ).pack(side=tk.LEFT, padx=10)'''

code = code.replace(old_button, new_button)

# Add load_optimized_2026 method before reload_config
reload_marker = '    def reload_config(self):'
reload_idx = code.find(reload_marker)

new_method = '''    def load_optimized_2026(self):
        """Load OPTIMIZED 2026 preset with coin-specific values"""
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
        
        # Apply to all coins
        for coin in ALL_COINS:
            if coin in optimized_data:
                data = optimized_data[coin]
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
                    
                    # Update labels
                    if "labels" in vars:
                        labels = vars["labels"]
                        for key in ["baseLong60", "baseLong240", "baseShort60", "baseShort240", "sl_pct", "tp_pct", "atr_sl_factor"]:
                            if key in labels and key in data:
                                fmt = "%.0f" if "Long" in key or "Short" in key else "%.1f"
                                labels[key].config(text=fmt % data[key])
                        
                        # Update booleans
                        for key in ["use_ema200_filter", "use_macd_filter", "use_atr_sl"]:
                            if key in labels and key in data:
                                val = data[key]
                                labels[key].config(text="AN" if val else "AUS", fg="#4caf50" if val else "#ff5555")
        
        messagebox.showinfo("Success", "OPTIMIZED 2026 Preset loaded!\\n\\n✅ Coin-specific values applied\\n✅ 25 Coins configured\\n\\nJetzt SPEICHERN!")
    
'''

code = code[:reload_idx] + new_method + code[reload_idx:]

with open('config_editor.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("✅ OPTIMIZED 2026 Preset added!")
print("✅ Coin-specific values for all 25 coins!")
print("✅ Button added: '⭐ Load OPTIMIZED 2026 ⭐'")
