#!/usr/bin/env python3
"""Prepare a private T+ Loco engine copy without touching the source checkout."""
from pathlib import Path
import os
import re
import sys
import tempfile


def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}; nothing written.")
    return text.replace(old, new, 1)


def atomic_write(path, content):
    path = Path(path)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: prepare_engine.py <packaged-engine-directory>")
    engine = Path(sys.argv[1]).expanduser().resolve()
    main_file = engine / "test_super.py"
    if not main_file.is_file():
        raise SystemExit(f"Missing engine entry point: {main_file}")

    source = main_file.read_text(encoding="utf-8")
    old_data = '''_potential_dir = "/Volumes/Expansion/netryx"
if os.path.exists(_potential_dir):
    DATA_DIR = _potential_dir
else:
    DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "netryx_data")'''
    new_data = '''# T+ Loco owns all writable application data; never write into the app bundle.
_tplus_data_dir = os.environ.get("TPLUS_LOCO_DATA_DIR")
if _tplus_data_dir:
    DATA_DIR = os.path.abspath(os.path.expanduser(_tplus_data_dir))
else:
    DATA_DIR = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "T+ Loco")'''
    source = replace_once(source, old_data, new_data, "DATA_DIR")
    source = replace_once(
        source,
        'SETTINGS_PATH = os.path.join(os.path.expanduser("~"), ".netryx_settings.json")',
        'SETTINGS_PATH = os.path.join(DATA_DIR, "settings.json")',
        "SETTINGS_PATH",
    )

    branding = {
        'master.title("Netryx Astra v2 | AI Geolocation")': 'master.title("T+ Loco | Location Intelligence")',
        'text="Netryx Astra", font=(UI_FONT, fs(22), \'bold\')': 'text="T+ Loco", font=(UI_FONT, fs(22), \'bold\')',
        "background=[('selected', '#5b21b6')]": "background=[('selected', '#650d22')]",
    }
    for old, new in branding.items():
        source = replace_once(source, old, new, "main UI branding")

    palette = {
        "BG": "#080507", "CARD": "#13090c", "FIELD": "#210b11",
        "FIELD_HOVER": "#351018", "FIELD_PRESSED": "#17070b",
        "ACCENT": "#d10b2f", "ACCENT_DARK": "#850019",
        "ACCENT_LIGHT": "#ff3152", "TEXT": "#fff1f3", "MUTED": "#b78b94",
    }
    for name, value in palette.items():
        pattern = rf"""(?m)^({name}\s*=\s*)['"][^'"]*['"]"""
        source, count = re.subn(pattern, lambda match, v=value: f'{match.group(1)}"{v}"', source)
        if count != 1:
            raise SystemExit(f"Palette {name}: expected exactly one declaration, found {count}; nothing written.")

    source = replace_once(
        source,
        'DEMO_INDEX_REPO = "netryx-hub/moscow-1km-1km"',
        "DEMO_INDEX_REPO = None  # Hosted demo intentionally disabled in T+ Loco",
        "hosted demo repository",
    )
    source = replace_once(
        source,
        "HUB_AVAILABLE = True",
        "HUB_AVAILABLE = False  # Remote Community Hub intentionally disabled",
        "remote hub availability",
    )
    source = replace_once(
        source,
        'text="Hub unavailable. Install: pip install huggingface_hub"',
        'text="Remote Community Hub is disabled. Local .netryx import/export remains available."',
        "remote hub status",
    )

    source = replace_once(
        source,
        "        self.hub_btn.pack(side='right')",
        "        self.hub_btn.pack_forget()  # Remote hub disabled in T+ Loco",
        "remote hub button",
    )
    source = replace_once(
        source,
        '        self._field_label(body, "Hugging Face token (only for uploading to the Community Hub)", top=12)',
        '        hf_token_label = self._field_label(body, "Hugging Face token (only for remote uploads)", top=12)',
        "remote token label",
    )
    hf_bind = '        self.get_token_btn.bind("<Button-1>", lambda e: open_hf_tokens())'
    source = replace_once(
        source,
        hf_bind,
        hf_bind + "\n        hf_token_label.pack_forget()\n        self.hf_token_entry.pack_forget()\n        self.get_token_btn.pack_forget()",
        "remote token link",
    )
    source = replace_once(
        source,
        'text="Made by Sairaj Balaji"',
        'text="T+ Loco · based on Netryx Astra V2 by Sairaj Balaji"',
        "upstream attribution",
    )
    demo_pack = "        demo.pack(fill='x', pady=(0, 12))"
    source = replace_once(
        source,
        demo_pack,
        demo_pack + "\n        demo.pack_forget()  # Hosted demo unavailable in private build",
        "hosted demo card",
    )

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
        source = replace_once(source, old, new, "remote hub method guard")

    demo_doc = '''        into view when it's ready."""
        if self._job_running():'''
    demo_disabled = '''        into view when it's ready."""
        self._set_status("The hosted sample demo is not included in T+ Loco. Build or import a local index.")
        return
        if self._job_running():'''
    source = replace_once(source, demo_doc, demo_disabled, "hosted demo action")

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
        source = replace_once(source, old, new, "remaining visible UI branding")

    mixvpr_file = engine / "mixvpr_utils.py"
    mixvpr_source = None
    if mixvpr_file.is_file():
        mixvpr_source = mixvpr_file.read_text(encoding="utf-8")
        old_models = '''_EXP = "/Volumes/Expansion/netryx"
if os.path.isdir(_EXP):
    MODELS_DIR = os.path.join(_EXP, "models_mixvpr")
else:
    MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models_mixvpr")'''
        new_models = '''_TPLUS_DATA = os.environ.get("TPLUS_LOCO_DATA_DIR")
if _TPLUS_DATA:
    MODELS_DIR = os.path.join(os.path.abspath(os.path.expanduser(_TPLUS_DATA)), "models_mixvpr")
else:
    MODELS_DIR = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "T+ Loco", "models_mixvpr")'''
        mixvpr_source = replace_once(mixvpr_source, old_models, new_models, "MixVPR data directory")

    # Validate all patched Python before touching either packaged file.
    compile(source, str(main_file), "exec")
    if mixvpr_source is not None:
        compile(mixvpr_source, str(mixvpr_file), "exec")

    # Stage both files first. The source checkout is never modified.
    staged = []
    try:
        for path, content in [(main_file, source)] + ([(mixvpr_file, mixvpr_source)] if mixvpr_source is not None else []):
            fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                handle.write(content)
            staged.append((Path(temporary), path))
        for temporary, destination in staged:
            os.replace(temporary, destination)
    finally:
        for temporary, _ in staged:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass

    print("Prepared packaged engine: T+ Loco branding, isolated data paths, and remote-hub isolation verified.")


if __name__ == "__main__":
    main()
