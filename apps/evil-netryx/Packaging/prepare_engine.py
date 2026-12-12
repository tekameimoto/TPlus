#!/usr/bin/env python3
"""Prepare an isolated T+ Loco engine copy.

Only the packaged copy is modified. The user's source checkout is never edited.
Changes are limited to app identity, UI colors, and writable data/cache paths.
"""
from pathlib import Path
import re
import sys

engine = Path(sys.argv[1]).expanduser().resolve()
main = engine / "test_super.py"
if not main.is_file():
    raise SystemExit(f"Missing engine entry point: {main}")

source = main.read_text(encoding="utf-8")
original = source

old_data = '''_potential_dir = "/Volumes/Expansion/netryx"
if os.path.exists(_potential_dir):
    DATA_DIR = _potential_dir
else:
    DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "netryx_data")'''
new_data = '''# T+ Loco owns its writable data directory. Never write into the .app bundle.
_tplus_data_dir = os.environ.get("TPLUS_LOCO_DATA_DIR")
if _tplus_data_dir:
    DATA_DIR = os.path.abspath(os.path.expanduser(_tplus_data_dir))
else:
    _potential_dir = "/Volumes/Expansion/netryx"
    if os.path.exists(_potential_dir):
        DATA_DIR = _potential_dir
    else:
        DATA_DIR = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "T+ Loco")'''
if old_data not in source:
    raise SystemExit("Expected DATA_DIR block not found; packaged engine was not modified.")
source = source.replace(old_data, new_data, 1)

old_settings = 'SETTINGS_PATH = os.path.join(os.path.expanduser("~"), ".netryx_settings.json")'
new_settings = 'SETTINGS_PATH = os.path.join(DATA_DIR, "settings.json")'
if old_settings not in source:
    raise SystemExit("Expected SETTINGS_PATH declaration not found; packaged engine was not modified.")
source = source.replace(old_settings, new_settings, 1)

branding = {
    'master.title("Netryx Astra v2 | AI Geolocation")': 'master.title("T+ Loco | Location Intelligence")',
    'text="Netryx Astra", font=(UI_FONT, fs(22), \'bold\')': 'text="T+ Loco", font=(UI_FONT, fs(22), \'bold\')',
    "background=[('selected', '#5b21b6')]": "background=[('selected', '#650d22')]",
}
for old, new in branding.items():
    if old not in source:
        raise SystemExit(f"Expected UI string not found: {old!r}; packaged engine was not modified.")
    source = source.replace(old, new, 1)

palette = {
    "BG": "#080507", "CARD": "#13090c", "FIELD": "#210b11",
    "FIELD_HOVER": "#351018", "FIELD_PRESSED": "#17070b",
    "ACCENT": "#d10b2f", "ACCENT_DARK": "#850019",
    "ACCENT_LIGHT": "#ff3152", "TEXT": "#fff1f3", "MUTED": "#b78b94",
}
for name, value in palette.items():
    pattern = rf"(?m)^({name}\\s*=\\s*)['\\"][^'\\"]*['\\"]"
    source, count = re.subn(pattern, lambda m, v=value: f'{m.group(1)}"{v}"', source, count=1)
    if count != 1:
        raise SystemExit(f"Expected exactly one palette declaration for {name}; found {count}.")

main.write_text(source, encoding="utf-8")

# Keep optional MixVPR weights in the same T+ Loco data root as indexes.
mixvpr = engine / "mixvpr_utils.py"
if mixvpr.is_file():
    text = mixvpr.read_text(encoding="utf-8")
    old_models = '''_EXP = "/Volumes/Expansion/netryx"
if os.path.isdir(_EXP):
    MODELS_DIR = os.path.join(_EXP, "models_mixvpr")
else:
    MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models_mixvpr")'''
    new_models = '''_TPLUS_DATA = os.environ.get("TPLUS_LOCO_DATA_DIR")
if _TPLUS_DATA:
    MODELS_DIR = os.path.join(os.path.abspath(os.path.expanduser(_TPLUS_DATA)), "models_mixvpr")
else:
    _EXP = "/Volumes/Expansion/netryx"
    if os.path.isdir(_EXP):
        MODELS_DIR = os.path.join(_EXP, "models_mixvpr")
    else:
        MODELS_DIR = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "T+ Loco", "models_mixvpr")'''
    if old_models in text:
        mixvpr.write_text(text.replace(old_models, new_models, 1), encoding="utf-8")

print("Prepared packaged engine: T+ Loco branding and user-writable data paths applied.")
