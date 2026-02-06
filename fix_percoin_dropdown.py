"""
FIX: Per-Coin Dropdown in build_override_editor muss auch Config direkt ändern!
"""

with open('config_editor.py', 'r', encoding='utf-8') as f:
    code = f.read()

# Finde die auto_update_on_change Funktion in build_override_editor
old_auto_update = '''            if profile in profiles:
                settings = profiles[profile]
                for key, value in settings.items():
                    widget_key = f"override_{coin}_{key}"
                    if widget_key in self.widgets:
                        if isinstance(value, bool):
                            self.widgets[widget_key].set(value)
                        else:
                            self.widgets[widget_key].set(str(value))'''

new_auto_update = '''            if profile in profiles:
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
                            self.widgets[widget_key].set(str(value))'''

code = code.replace(old_auto_update, new_auto_update)

with open('config_editor.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("✅ Per-Coin Dropdown update FIXED!")
