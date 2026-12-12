#!/usr/bin/env python3
"""Apply only EVIL T+ presentation edits to Netryx's Tkinter UI.

Makes a timestamped backup. Does not touch search, models, matching, coordinates,
indexing, persistence, Community Hub logic, or file formats.
"""
from datetime import datetime
from pathlib import Path
import re
import shutil
import sys

target = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else Path("test_super.py").resolve()
if not target.is_file():
    raise SystemExit(f"Cannot find Netryx UI file: {target}")
source = target.read_text(encoding="utf-8")
original = source

palette = {
    "BG": "#080507", "CARD": "#13090c", "FIELD": "#210b11",
    "FIELD_HOVER": "#351018", "FIELD_PRESSED": "#17070b",
    "ACCENT": "#d10b2f", "ACCENT_DARK": "#850019",
    "ACCENT_LIGHT": "#ff3152", "TEXT": "#fff1f3", "MUTED": "#b78b94",
}
for name, value in palette.items():
    pattern = rf"(?m)^({name}\s*=\s*)['\"][^'\"]*['\"]"
    source, count = re.subn(pattern, lambda m, v=value: f'{m.group(1)}"{v}"', source, count=1)
    if count != 1:
        raise SystemExit(f"Expected one UI palette declaration for {name}; found {count}. No changes written.")

replacements = {
    'master.title("Netryx Astra v2 | AI Geolocation")': 'master.title("EVIL T+ Netryx | AI Geolocation")',
    'text="Netryx Astra", font=(UI_FONT, fs(22), \'bold\')': 'text="EVIL T+", font=(UI_FONT, fs(22), \'bold\')',
    "background=[('selected', '#5b21b6')]": "background=[('selected', '#650d22')]",
}
for old, new in replacements.items():
    if old not in source:
        raise SystemExit(f"Expected UI branding string not found: {old!r}. No changes written.")
    source = source.replace(old, new, 1)

backup = target.with_name(target.name + ".pre-evil-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
shutil.copy2(target, backup)
target.write_text(source, encoding="utf-8")
print(f"EVIL T+ UI theme applied. Backup: {backup}")
