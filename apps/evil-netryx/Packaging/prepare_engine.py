#!/usr/bin/env python3
"""Prepare an isolated T+ Loco engine copy; never modify the source checkout."""
from pathlib import Path
import re
import sys

engine = Path(sys.argv[1]).expanduser().resolve()
main = engine / "test_super.py"
if not main.is_file():
    raise SystemExit(f"Missing engine entry point: {main}")
source = main.read_text(encoding="utf-8")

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
if old_settings not in source:
    raise SystemExit("Expected SETTINGS_PATH declaration not found; packaged engine was not modified.")
source = source.replace(old_settings, 'SETTINGS_PATH = os.path.join(DATA_DIR, "settings.json")', 1)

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
    pattern = rf"""(?m)^({name}\s*=\s*)['"][^'"]*['"]"""
    source, count = re.subn(pattern, lambda m, v=value: f'{m.group(1)}"{v}"', source, count=1)
    if count != 1:
        raise SystemExit(f"Expected exactly one palette declaration for {name}; found {count}.")

# Remove the upstream-hosted sample demo from the packaged private build.
source = source.replace(
    'DEMO_INDEX_REPO = "netryx-hub/moscow-1km-1km"',
    "DEMO_INDEX_REPO = None  # T+ Loco does not use the upstream hosted demo",
    1,
)
# Keep local .netryx bundle helpers importable, but disable remote hub discovery,
# downloads, and uploads so the app does not use the original hosted community namespace.
source = source.replace(
    "HUB_AVAILABLE = True",
    "HUB_AVAILABLE = False  # Remote Community Hub disabled in the private T+ build",
    1,
)
source = source.replace(
    'text="Hub unavailable. Install: pip install huggingface_hub"',
    'text="Remote Community Hub disabled in this private build. Local .netryx import/export remains available."',
    1,
)
# Remove remote-only controls from the visible interface. Local index selection,
# creation, and .netryx import/export remain available.
hub_pack = "        self.hub_btn.pack(side='right')"
if hub_pack not in source:
    raise SystemExit("Expected Community Hub button layout not found.")
source = source.replace(hub_pack, "        self.hub_btn.pack_forget()  # Remote hub disabled in T+ Loco", 1)

hf_label = '        self._field_label(body, "Hugging Face token (only for uploading to the Community Hub)", top=12)'
if hf_label not in source:
    raise SystemExit("Expected remote token label not found.")
source = source.replace(hf_label, '        hf_token_label = self._field_label(body, "Hugging Face token (only for remote uploads)", top=12)', 1)
hf_bind = '        self.get_token_btn.bind("<Button-1>", lambda e: open_hf_tokens())'
if hf_bind not in source:
    raise SystemExit("Expected remote token link not found.")
source = source.replace(
    hf_bind,
    hf_bind + "\n        hf_token_label.pack_forget()\n        self.hf_token_entry.pack_forget()\n        self.get_token_btn.pack_forget()",
    1,
)

# Keep the engine credit visible while making T+ Loco the product identity.
source = source.replace(
    'text="Made by Sairaj Balaji"',
    'text="T+ Loco · based on Netryx Astra V2 by Sairaj Balaji"',
    1,
)
demo_pack = "        demo.pack(fill='x', pady=(0, 12))"
if demo_pack not in source:
    raise SystemExit("Expected demo card layout not found.")
source = source.replace(demo_pack, demo_pack + "\n        demo.pack_forget()  # No upstream demo service in T+ Loco", 1)

guards = {
    "    def _hub_search(self, hub_win):\n": '''    def _hub_search(self, hub_win):
        if not HUB_AVAILABLE:
            self._hub_status.config(text="Remote Community Hub is disabled. Use local .netryx import/export.")
            return
''',
    "    def _hub_download(self, hub_win):\n": '''    def _hub_download(self, hub_win):
        if not HUB_AVAILABLE:
            self._hub_status.config(text="Remote downloads are disabled. Import a local .netryx bundle instead.")
            return
''',
    "    def _hub_upload(self, hub_win):\n": '''    def _hub_upload(self, hub_win):
        if not HUB_AVAILABLE:
            self._hub_status.config(text="Remote uploads are disabled in this private build.")
            return
''',
}
for old, new in guards.items():
    if old not in source:
        raise SystemExit(f"Expected Community Hub method not found: {old.strip()}")
    source = source.replace(old, new, 1)

demo_method = '''        into view when it's ready."""
        if self._job_running():'''
demo_replacement = '''        into view when it's ready."""
        self._set_status("The hosted sample demo is not included in T+ Loco. Build or import a local index.")
        return
        if self._job_running():'''
if demo_method not in source:
    raise SystemExit("Expected demo method body not found.")
source = source.replace(demo_method, demo_replacement, 1)


# Finish replacing the upstream product name throughout visible Tk windows,
# onboarding, help text, dialogs, and exported-index labels. Keep .netryx as
# the compatible file extension and preserve the upstream attribution above.
ui_branding = {
    '"Welcome to Netryx Astra"': '"Welcome to T+ Loco"',
    '"Netryx finds where a street-level photo was taken by comparing it with "': '"T+ Loco finds where a street-level photo was taken by comparing it with "',
    '"The quickest way to see Netryx work: this loads a small sample index of "': '"The quickest way to see T+ Loco work: this loads a small sample index of "',
    '"Create an index: build an index for a new area yourself. Netryx downloads "': '"Create an index: build an index for a new area yourself. T+ Loco downloads "',
    'win.title("Netryx tour")': 'win.title("T+ Loco tour")',
    '"Quit Netryx?"': '"Quit T+ Loco?"',
    'hub_win.title("Netryx Community Hub")': 'hub_win.title("T+ Loco Community Hub")',
    'filetypes=[("Netryx Index", "*.netryx")]': 'filetypes=[("T+ Loco Index", "*.netryx")]',
    'initialfile=f"netryx_index_{int(self.radius_var.get())}km.netryx"': 'initialfile=f"tplus_loco_index_{int(self.radius_var.get())}km.netryx"',
    'name=f"Netryx Index {self.radius_var.get()}km"': 'name=f"T+ Loco Index {self.radius_var.get()}km"',
    'description="Exported from Netryx Drishti"': 'description="Exported from T+ Loco"',
    'filetypes=[("Netryx Index", "*.netryx"), ("All files", "*.*")]': 'filetypes=[("T+ Loco Index", "*.netryx"), ("All files", "*.*")]',
    'title="Import Netryx Index"': 'title="Import T+ Loco Index"',
    'help_win.title("Netryx Drishti - Technical User Guide")': 'help_win.title("T+ Loco - Technical User Guide")',
    'text="Netryx Astra v2 Engine Reference"': 'text="T+ Loco Engine Reference"',
    '"Netryx is built on a global-to-local visual search pipeline.': '"T+ Loco is built on a global-to-local visual search pipeline.',
    '"When you run a search, Netryx goes through three distinct stages': '"When you run a search, T+ Loco goes through three distinct stages',
    '".netryx_tour_v2_seen"': '".tplus_loco_tour_seen"',
}
for old, new in ui_branding.items():
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one remaining UI branding anchor {old!r}; found {count}.")
    source = source.replace(old, new, 1)


main.write_text(source, encoding="utf-8")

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
    if old_models not in text:
        raise SystemExit("Expected MixVPR model directory block not found.")
    mixvpr.write_text(text.replace(old_models, new_models, 1), encoding="utf-8")

print("Prepared packaged engine: T+ Loco identity, local data paths, and remote-hub isolation applied.")
