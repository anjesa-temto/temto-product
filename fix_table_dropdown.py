"""
FIX: Tabellen-Dropdown Update muss auch Config direkt ändern!
"""

with open('config_editor.py', 'r', encoding='utf-8') as f:
    code = f.read()

# Finde und ersetze die make_update Funktion
old_update = '''                    # Update widgets too
                    for key, value in data.items():
                        widget_key = f"override_{coin_name}_{key}"
                        if widget_key in self.widgets:
                            if isinstance(value, bool):
                                self.widgets[widget_key].set(value)
                            else:
                                self.widgets[widget_key].set(str(value))'''

new_update = '''                    # CRITICAL FIX: Update config DIRECTLY!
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
                                self.widgets[widget_key].set(str(value))'''

code = code.replace(old_update, new_update)

with open('config_editor.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("✅ Tabellen-Dropdown update FIXED!")
