with open('config_editor.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find and remove old apply_to_this_coin function
new_lines = []
skip = False
skip_count = 0

for i, line in enumerate(lines):
    if 'def apply_to_this_coin():' in line:
        skip = True
        skip_count = 0
        continue
    
    if skip:
        skip_count += 1
        # Skip until we find the separator or next function
        if 'ttk.Separator(scrollable' in line or skip_count > 50:
            skip = False
            new_lines.append(line)
            continue
        continue
    
    new_lines.append(line)

with open('config_editor.py', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("✅ Alte Funktion entfernt!")
