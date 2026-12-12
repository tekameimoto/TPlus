#!/usr/bin/env python3
"""Prepare a private T+ Loco engine copy without touching the source checkout."""
from pathlib import Path
import os
import re
import stat
import sys
import tempfile


def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count} for {old[:120]!r}; nothing written.")
    return text.replace(old, new, 1)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: prepare_engine.py <packaged-engine-directory>")
    if os.environ.get("TPLUS_LOCO_BUILD_STAGING") != "1":
        raise SystemExit("Refusing to patch an arbitrary checkout. Run Packaging/build_app.sh.")
    engine = Path(sys.argv[1]).expanduser().resolve()
    if (
        engine.name != "TPlusLocoEngine"
        or engine.parent.name != "Resources"
        or engine.parent.parent.name != "Contents"
        or engine.parent.parent.parent.name != "T+ Loco.app"
        or not any(parent.name.startswith(".tplus-loco-build.") for parent in engine.parents)
    ):
        raise SystemExit(f"Refusing to patch outside a T+ Loco staging bundle: {engine}")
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

    # The first-run tour must not direct users to the disabled hosted demo or Hub.
    demo_tour = '''            ("Try the demo",
             "The quickest way to see Netryx work: this loads a small sample index of "
             "central Moscow and a sample photo taken there. Then press Run Search and "
             "watch it find the spot.\\n\\n"
             "The first time, the sample index (about 180 MB) downloads from the Community Hub.",
             lambda: self.demo_frame),
'''
    source = replace_once(source, demo_tour, "", "disabled demo tour step")
    hub_tour = '''            ("Step 1 · Community Hub",
             "The quickest way to start: download a ready-made index that someone else "
             "built, such as New York or Moscow.\\n\\n"
             "Once downloaded it becomes the active index, and its area fills in step 2.",
             lambda: self.hub_btn),
'''
    source = replace_once(source, hub_tour, "", "disabled hub tour step")
    source = replace_once(source, "outlined in purple.", "outlined in red.", "tour accent wording")
    source = replace_once(source, "The purple line under the button", "The red line under the button", "progress accent wording")
    source = replace_once(
        source,
        "Uploading to the Community Hub needs a free Hugging Face token, entered here.",
        "Local .netryx files can be shared directly. Import a file someone sent you or export your active index.",
        "local sharing tour wording",
    )

    ui_branding = {
        '"Welcome to Netryx Astra"': '"Welcome to T+ Loco"',
        '"Netryx finds where a street-level photo was taken by comparing it with "': '"T+ Loco finds where a street-level photo was taken by comparing it with "',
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
        '"or download one from the Community Hub."': '"or import a local .netryx index file."',
        '"⚠ No index selected. Select one in step 1 or download one from the Community Hub."': '"⚠ No index selected. Select one in step 1 or import a local .netryx index file."',
        '"Step 1: select an index or download one from the Community Hub, or press Try the demo."': '"Step 1: select an existing index or import a local .netryx index file."',
        '"Welcome to Netryx Astra"': '"Welcome to T+ Loco"',
        '"Netryx finds where a street-level photo was taken by comparing it with "': '"T+ Loco finds where a street-level photo was taken by comparing it with "',
        '"Create an index: build an index for a new area yourself. Netryx downloads "': '"Create an index: build an index for a new area yourself. T+ Loco downloads "',
        '"Netryx is built on a global-to-local visual search pipeline.': '"T+ Loco is built on a global-to-local visual search pipeline.',
        '"When you run a search, Netryx goes through three distinct stages': '"When you run a search, T+ Loco goes through three distinct stages',
        '("The Astra Search Pipeline",': '("The T+ Loco Search Pipeline",',
    }
    for old, new in ui_branding.items():
        source = replace_once(source, old, new, "remaining visible UI branding")

    source = replace_once(
        source,
        "to ensure millimetric accuracy:",
        "to deliver high-precision candidate matching:",
        "help accuracy wording",
    )

    # Keep every remaining upstream purple accent inside the red T+ palette.
    for old_color, new_color in {
        "#8b5cf6": "#d10b2f", "#7c3aed": "#850019",
        "#a78bfa": "#ff3152", "#5b21b6": "#650d22",
    }.items():
        source = source.replace(old_color, new_color)

    # Prevent direct access to the disabled remote Hub even if a hidden widget
    # or an old callback is invoked programmatically.
    source = replace_once(
        source,
        "    def show_community_hub(self):\n",
        '    def show_community_hub(self):\n        if not HUB_AVAILABLE:\n            self._set_status("Remote Community Hub is disabled in this private build.")\n            return\n',
        "remote Hub window guard",
    )

    # The help guide describes the local workflow, not the disabled remote Hub.
    source = replace_once(
        source,
        '"• **Community Hub**: Browse and download pre-built city indexes directly into your local database. This saves you hours of processing time.\\n\\n"',
        '"• **Local bundles**: Import and export compatible .netryx index files without an account.\\n\\n"',
        "help guide local bundles",
    )
    source = replace_once(
        source,
        '"• **Contributing**: Have a GPU and the time to index your neighborhood? Use the \'Upload\' button in the Community Hub to share your index with the world.\\n\\n"',
        "",
        "help guide remote contribution",
    )
    token_help = '''             "### Hugging Face Tokens\\n"
             "To upload and contribute city indexes, you need a Hugging Face Access Token:\\n"
             "1. Create a free account at [huggingface.co](https://huggingface.co).\\n"
             "2. Go to **Settings > Access Tokens**.\\n"
             "3. Create a new token with **'Write'** permissions.\\n"
             "4. Paste it into the token field in the sidebar.\\n\\n"'''
    source = replace_once(source, token_help, "", "help guide remote token instructions")

    # Recolor hard-coded subwindow accents/backgrounds as well as the main palette.
    hardcoded_palette = {
        "#0a0a0f": "#080507", "#1a1a2e": "#13090c",
        "#12121a": "#17070b", "#2d2d3f": "#210b11",
        "#252538": "#351018", "#11111a": "#13090c",
        "#23233a": "#210b11", "#1e3a5f": "#850019",
        "#1e3a8a": "#850019", "#2d4a6f": "#351018",
        "#0f2a4f": "#13090c", "#3b82f6": "#d10b2f",
        "#00ff9d": "#ff3152", "#ffd700": "#ff3152",
        "#f3f4f6": "#fff1f3", "#9ca3af": "#b78b94",
    }
    for old_color, new_color in hardcoded_palette.items():
        source = source.replace(old_color, new_color)

    # MASt3R is a shared singleton. Serialize its forward calls across the
    # parallel search-region threads to avoid overlapping MPS/CUDA inference.
    source = replace_once(
        source,
        "mast3r_lock = threading.Lock()",
        "mast3r_lock = threading.Lock()\nmast3r_inference_lock = threading.Lock()",
        "MASt3R inference lock",
    )
    source = replace_once(
        source,
        "                                m3_matches0, m3_matches1, m3_conf = get_mast3r_matches(query_img_resize, crop_pil, mast3r)",
        "                                with mast3r_inference_lock:\n                                    m3_matches0, m3_matches1, m3_conf = get_mast3r_matches(query_img_resize, crop_pil, mast3r)",
        "serialize MASt3R inference",
    )

    # Keep each progressive search result paired with the search region that
    # produced it; multiple search threads must not share a mutable UI context.
    source = replace_once(
        source,
        "q.put(('match_update', best))",
        "q.put(('match_update', best, query_img_resize, crop_fov, crop_size, center, radius))",
        "per-result search display context",
    )
    source = replace_once(
        source,
        '''                elif msg[0] == 'match_update':
                    match_res = msg[1]
                    if hasattr(self, 'current_search_context'):
                        self._clear_coverage_markers()
                        self._handle_match_done(match_res, *self.current_search_context)''',
        '''                elif msg[0] == 'match_update':
                    match_res = msg[1]
                    if len(msg) >= 7:
                        self._clear_coverage_markers()
                        self._handle_match_done(match_res, *msg[2:7])
                    elif hasattr(self, 'current_search_context'):
                        self._clear_coverage_markers()
                        self._handle_match_done(match_res, *self.current_search_context)''',
        "match update context consumption",
    )
    source = replace_once(
        source,
        '''        def run_search_background():
            threads = []''',
        '''        def run_search_background():
            # Discard stale results left by any previous interrupted search.
            while True:
                try:
                    self.results_queue.get_nowait()
                except queue.Empty:
                    break
            threads = []''',
        "clear stale search results",
    )

    source = replace_once(
        source,
        '''            with open(manifest_path, "r") as f:
                manifest = json.load(f)

            manifest["path"] = index_path''',
        '''            with open(manifest_path, "r") as f:
                manifest = json.load(f)
            if not isinstance(manifest, dict):
                continue

            manifest["path"] = index_path''',
        "skip non-object index manifests",
    )

    # Ignore hidden/incomplete import staging directories and malformed indexes.
    source = replace_once(
        source,
        '''    for index_id in os.listdir(indexes_dir):
        index_path = os.path.join(indexes_dir, index_id)
        manifest_path = os.path.join(index_path, "manifest.json")

        if not os.path.isfile(manifest_path):
            continue''',
        '''    for index_id in os.listdir(indexes_dir):
        if index_id.startswith("."):
            continue
        index_path = os.path.join(indexes_dir, index_id)
        manifest_path = os.path.join(index_path, "manifest.json")

        if not os.path.isdir(index_path) or not os.path.isfile(manifest_path):
            continue
        if not os.path.isfile(os.path.join(index_path, "metadata.npz")):
            continue
        if not any(os.path.isfile(os.path.join(index_path, filename)) for filename in
                   ("megaloc_descriptors.npy", "mixvpr_descriptors.npy")):
            continue''',
        "ignore incomplete indexes during scan",
    )
    source = replace_once(
        source,
        '''    desc_path_check = os.path.join(index_path, desc_name)
    if not os.path.isfile(desc_path_check):
        raise FileNotFoundError(''',
        '''    desc_path_check = os.path.join(index_path, desc_name)
    if not os.path.isfile(os.path.join(index_path, "metadata.npz")):
        raise FileNotFoundError(f"Index {index_id}: metadata.npz is missing.")
    if not os.path.isfile(desc_path_check):
        raise FileNotFoundError(''',
        "validate metadata when loading index",
    )

    # Loading an index must also synchronize the encoder used by the NEXT
    # indexing run. Upstream load_index() changed ACTIVE_ENCODER but left the
    # batch encoder and parts directory stale, which could mix descriptors.
    source = replace_once(
        source,
        "    global ACTIVE_ENCODER\n    global ENCODER_USES_PCA\n",
        "    global ACTIVE_ENCODER\n    global ENCODER_USES_PCA\n    global MEGALOC_PARTS_DIR\n    global _BATCH_ENCODE\n",
        "load-index encoder globals",
    )
    old_encoder_sync = '''    ACTIVE_ENCODER = encoder
    COMPACT_INDEX_DIR = index_path'''
    new_encoder_sync = '''    if encoder == "mixvpr":
        import mixvpr_utils as _MX
        MEGALOC_PARTS_DIR = os.path.join(DATA_DIR, "mixvpr_parts")
        _BATCH_ENCODE = _MX.batch_extract_mixvpr
        ENCODER_USES_PCA = False
    else:
        MEGALOC_PARTS_DIR = os.path.join(DATA_DIR, "megaloc_parts")
        _BATCH_ENCODE = batch_extract_megaloc
        ENCODER_USES_PCA = True
    os.makedirs(MEGALOC_PARTS_DIR, exist_ok=True)
    ACTIVE_ENCODER = encoder
    COMPACT_INDEX_DIR = index_path'''
    source = replace_once(source, old_encoder_sync, new_encoder_sync, "load-index encoder synchronization")
    source = replace_once(
        source,
        "                loaded_manifest = load_index(picked_ids[0])",
        "                loaded_manifest = load_index(picked_ids[0])\n                self.encoder_var.set(ACTIVE_ENCODER)",
        "index selector encoder display",
    )
    source = replace_once(
        source,
        '''                def on_done():
                    self._set_status(f"✅ Imported: {manifest.get('name', 'Unknown')} — Ready to search!")''',
        '''                def on_done():
                    self.encoder_var.set(ACTIVE_ENCODER)
                    self._set_status(f"✅ Imported: {manifest.get('name', 'Unknown')} — Ready to search!")''',
        "imported index encoder display",
    )

    source = replace_once(
        source,
        '''                except Exception as e:
                    print(f"Stage 2 MASt3R error: {e}")''',
        '''                except Exception as e:
                    # A Stage-2 exception must not leave prefetch workers running.
                    pool = locals().get("prefetch_pool")
                    if pool is not None:
                        try:
                            pool.shutdown(wait=False, cancel_futures=True)
                        except Exception:
                            pass
                    print(f"Stage 2 MASt3R error: {e}")''',
        "MASt3R prefetch cleanup",
    )

    source = replace_once(
        source,
        '''    with open(manifest_path, "r") as f:
        manifest = json.load(f)

    # Normalize coverage fields -- Hub-built bundles use flat center_lat/''',
        '''    with open(manifest_path, "r") as f:
        manifest = json.load(f)
    if not isinstance(manifest, dict):
        raise ValueError(f"Index {index_id}: manifest.json must contain a JSON object.")

    # Normalize coverage fields -- Hub-built bundles use flat center_lat/''',
        "validate index manifest object",
    )

    # Recover legacy MixVPR indexes created before encoder-specific filenames
    # were fixed. Those 512-dim indexes were saved as megaloc_descriptors.npy.
    old_load_encoder = '''    if encoder == "mixvpr" and not mixvpr_exists and megaloc_exists:
        print(f"[INDEX] WARNING: manifest for {index_id} claims 'mixvpr' but "
              f"only megaloc_descriptors.npy exists on disk. Using megaloc "
              f"instead (the manifest is stale/wrong, not the data).")
        encoder = "megaloc"
    elif encoder != "mixvpr" and not megaloc_exists and mixvpr_exists:
        print(f"[INDEX] WARNING: manifest for {index_id} claims '{encoder}' but "
              f"only mixvpr_descriptors.npy exists on disk. Using mixvpr "
              f"instead (the manifest is stale/wrong, not the data).")
        encoder = "mixvpr"

    if encoder == "mixvpr":
        desc_name = "mixvpr_descriptors.npy"
        ENCODER_USES_PCA = False
    else:
        desc_name = "megaloc_descriptors.npy"
        ENCODER_USES_PCA = True'''
    new_load_encoder = '''    legacy_misnamed_mixvpr = False
    if encoder == "mixvpr" and not mixvpr_exists and megaloc_exists:
        legacy_descriptors = np.load(megaloc_path, mmap_mode="r")
        if legacy_descriptors.ndim != 2:
            raise ValueError(
                f"Index {index_id} has malformed legacy descriptors: expected a 2D matrix, got shape {legacy_descriptors.shape}."
            )
        stored_dim = int(legacy_descriptors.shape[1])
        if stored_dim in (512, 4096):
            legacy_misnamed_mixvpr = True
            print(f"[INDEX] Recovered legacy MixVPR descriptors stored under the old MegaLoc filename.")
        elif stored_dim == MEGALOC_RAW_DIM:
            print(f"[INDEX] WARNING: manifest for {index_id} claims MixVPR but the descriptor dimension is MegaLoc; using MegaLoc.")
            encoder = "megaloc"
        else:
            raise ValueError(
                f"Index {index_id} has a legacy MixVPR manifest but an unsupported {stored_dim}-dim descriptor file. Rebuild this index with the current T+ Loco version."
            )
    elif encoder != "mixvpr" and not megaloc_exists and mixvpr_exists:
        print(f"[INDEX] WARNING: manifest for {index_id} claims '{encoder}' but only mixvpr_descriptors.npy exists. Using MixVPR.")
        encoder = "mixvpr"

    if encoder == "mixvpr":
        desc_name = "megaloc_descriptors.npy" if legacy_misnamed_mixvpr else "mixvpr_descriptors.npy"
        ENCODER_USES_PCA = False
    else:
        desc_name = "megaloc_descriptors.npy"
        ENCODER_USES_PCA = True'''
    source = replace_once(source, old_load_encoder, new_load_encoder, "legacy MixVPR index recovery")

    # Correct the upstream index builder's encoder-specific output naming.
    # MixVPR descriptors must never be written under the MegaLoc filename, and
    # already-compact MixVPR descriptors must not be PCA-reduced a second time.
    source = replace_once(
        source,
        "    needs_pca = raw_dim > INDEX_TARGET_DIM",
        '    COMPACT_PCA_PATH = None\n    needs_pca = build_encoder == "megaloc" and raw_dim > INDEX_TARGET_DIM',
        "encoder-aware PCA selection",
    )
    source = replace_once(
        source,
        "    valid_idx = np.where(valid_mask)[0]",
        '    valid_idx = np.where(valid_mask)[0]\n    if len(valid_idx) == 0:\n        print("[INDEX] ERROR: No entries have valid coordinates; refusing to publish an empty index.")\n        return False',
        "empty index protection",
    )
    source = replace_once(
        source,
        '    COMPACT_DESCS_PATH = os.path.join(COMPACT_INDEX_DIR, "megaloc_descriptors.npy")',
        '    descriptor_filename = "mixvpr_descriptors.npy" if build_encoder == "mixvpr" else "megaloc_descriptors.npy"\n    COMPACT_DESCS_PATH = os.path.join(COMPACT_INDEX_DIR, descriptor_filename)',
        "encoder-specific descriptor filename",
    )
    source = replace_once(
        source,
        '''        build_compact_index(status=build_status)
        q.put(('status', f"Done! Index ready. {total_extracted} new entries added."))''',
        '''        built = build_compact_index(status=build_status)
        if not built:
            raise RuntimeError("Index creation produced no usable entries. Check panorama coverage, downloads, and coordinate metadata.")
        q.put(('status', f"Done! Index ready. {total_extracted} new entries added."))''',
        "index build result handling",
    )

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
        mixvpr_source = replace_once(
            mixvpr_source,
            '_VPR_REPO = os.path.join(torch.hub.get_dir(), "gmberton_VPR-methods-evaluation_master")',
            '''_BUNDLED_VPR_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "vpr-methods"))
_VPR_REPO = (
    _BUNDLED_VPR_REPO
    if os.path.isdir(os.path.join(_BUNDLED_VPR_REPO, "vpr_models"))
    else os.path.join(torch.hub.get_dir(), "gmberton_VPR-methods-evaluation_master")
)''',
            "bundled MixVPR architecture path",
        )

    # Patch local bundle helpers in the packaged copy only. This fixes MixVPR
    # export discovery and prevents untrusted bundle IDs from escaping indexes/.
    hub_file = engine / "netryx_hub.py"
    if not hub_file.is_file():
        raise SystemExit("Missing netryx_hub.py; local .netryx import/export cannot be packaged.")
    hub_source = hub_file.read_text(encoding="utf-8")
    old_desc = '''    # Try both possible descriptor filenames
    descs_path = os.path.join(index_dir, "megaloc_descriptors.npy")
    if not os.path.exists(descs_path):
        descs_path = os.path.join(index_dir, "cosplace_descriptors.npy")'''
    new_desc = '''    # Support both current encoders and legacy CosPlace-named indexes.
    descriptor_candidates = (
        ("megaloc_descriptors.npy", "MegaLoc"),
        ("mixvpr_descriptors.npy", "MixVPR"),
        ("cosplace_descriptors.npy", "MixVPR"),
    )
    descs_path = None
    descriptor_model = None
    for filename, model_name in descriptor_candidates:
        candidate = os.path.join(index_dir, filename)
        if os.path.isfile(candidate):
            descs_path, descriptor_model = candidate, model_name
            break
    if descs_path is None:
        raise FileNotFoundError(f"No supported descriptor file found in {index_dir}")'''
    hub_source = replace_once(hub_source, old_desc, new_desc, "bundle descriptor discovery")
    hub_source = replace_once(
        hub_source,
        "    desc_dim = descs.shape[1]",
        '''    desc_dim = descs.shape[1]
    # Older builds wrote default 512-dim MixVPR descriptors using the MegaLoc
    # filename while correctly recording MixVPR in the index manifest.
    local_manifest_path = os.path.join(index_dir, "manifest.json")
    if descriptor_model == "MegaLoc" and os.path.basename(descs_path) == "megaloc_descriptors.npy" and os.path.isfile(local_manifest_path):
        try:
            with open(local_manifest_path, "r", encoding="utf-8") as local_manifest_file:
                local_manifest = json.load(local_manifest_file)
            if str(local_manifest.get("descriptor_model", "")).lower() == "mixvpr":
                if int(desc_dim) in (512, 4096):
                    descriptor_model = "MixVPR"
                else:
                    raise ValueError(
                        f"Legacy MixVPR index has {desc_dim}-dim descriptors; export is unsafe. Rebuild it with the current T+ Loco version."
                    )
        except ValueError:
            raise
        except Exception:
            pass''',
        "legacy MixVPR bundle detection",
    )

    hub_source = replace_once(
        hub_source,
        '"raw_descriptor_dim": 8448,',
        '"raw_descriptor_dim": 8448 if descriptor_model == "MegaLoc" else int(desc_dim),',
        "bundle raw descriptor dimension",
    )
    old_model = '''        "descriptor_model": "MegaLoc" if os.path.exists(
            os.path.join(index_dir, "megaloc_descriptors.npy")
        ) else "MixVPR",'''
    hub_source = replace_once(hub_source, old_model, '        "descriptor_model": descriptor_model,', "bundle model metadata")

    # Export to a temporary archive and atomically replace the chosen file only
    # after the ZIP is complete and its checksum has been computed.
    hub_source = replace_once(
        hub_source,
        '''    tmp_dir = tempfile.mkdtemp(prefix="netryx_bundle_",
                               dir=os.path.dirname(os.path.abspath(output_path)) or None)
    try:''',
        '''    tmp_dir = tempfile.mkdtemp(prefix="netryx_bundle_",
                               dir=os.path.dirname(os.path.abspath(output_path)) or None)
    staged_bundle = os.path.join(tmp_dir, "bundle.netryx")
    try:''',
        "stage local bundle export",
    )
    hub_source = replace_once(
        hub_source,
        "with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as zf:",
        "with zipfile.ZipFile(staged_bundle, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as zf:",
        "write staged local bundle",
    )
    bundle_start = hub_source.index("def create_bundle(")
    hash_start = hub_source.index("    # Compute SHA256 (streamed", bundle_start)
    hash_end = hub_source.index("    size_mb =", hash_start)
    hash_block = hub_source[hash_start:hash_end]
    hub_source = hub_source[:hash_start] + hub_source[hash_end:]
    hash_block = hash_block.replace("open(output_path, 'rb')", "open(staged_bundle, 'rb')")
    hash_block = hash_block.replace("os.path.getsize(output_path)", "os.path.getsize(staged_bundle)")
    hash_block += "    os.replace(staged_bundle, output_path)\n"
    hash_block = "\n".join(("    " + line if line else line) for line in hash_block.rstrip().splitlines()) + "\n"
    finally_marker = "    finally:\n        shutil.rmtree(tmp_dir, ignore_errors=True)\n"
    finally_pos = hub_source.index(finally_marker, bundle_start)
    hub_source = hub_source[:finally_pos] + hash_block + hub_source[finally_pos:]

    extract_start = hub_source.index("def extract_bundle(")
    extract_end = hub_source.index("# ─────────────────────────────────────────────────────────────────\n# Hugging Face Hub integration", extract_start)
    safe_extract = '''def extract_bundle(bundle_path, index_dir):
    """Safely import a local .netryx bundle into the app's indexes directory."""
    with zipfile.ZipFile(bundle_path, "r") as zf:
        members = zf.infolist()
        member_names = [member.filename for member in members]
        names = set(member_names)
        if len(member_names) != len(names):
            raise ValueError("Invalid .netryx bundle: duplicate archive entries are not allowed.")
        allowed = {"manifest.json", "descriptors.npy", "metadata.npz", "pca_model.pkl", "index_info.txt"}
        unexpected = names - allowed
        if unexpected:
            raise ValueError(f"Invalid .netryx bundle: unexpected entries: {', '.join(sorted(unexpected))}")
        for member in members:
            if member.is_dir() or (member.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("Invalid .netryx bundle: directories and symbolic links are not allowed.")
        required = {"manifest.json", "descriptors.npy", "metadata.npz"}
        missing = required - names
        if missing:
            raise ValueError(f"Invalid .netryx bundle; missing: {', '.join(sorted(missing))}")
        if zf.getinfo("manifest.json").file_size > 1024 * 1024:
            raise ValueError("Invalid .netryx bundle: manifest exceeds 1 MiB.")
        os.makedirs(index_dir, exist_ok=True)
        if sum(member.file_size for member in members) > 0:
            free_bytes = shutil.disk_usage(index_dir).free
            required_bytes = sum(member.file_size for member in members)
            if required_bytes > max(0, free_bytes - 128 * 1024 * 1024):
                raise OSError("Not enough free disk space to safely import this .netryx bundle.")

        manifest = json.loads(zf.read("manifest.json"))
        if not isinstance(manifest, dict):
            raise ValueError("Invalid .netryx manifest: expected an object.")
        for field in ("name", "center_lat", "center_lon", "radius_km", "num_entries", "descriptor_dim"):
            if field not in manifest:
                raise ValueError(f"Invalid .netryx manifest: missing {field}.")

        raw_index_id = manifest.get("index_id")
        try:
            index_id = str(uuid.UUID(str(raw_index_id))) if raw_index_id else str(uuid.uuid4())
        except (ValueError, TypeError, AttributeError):
            # Old or malformed IDs get a fresh safe UUID; never use archive text as a path.
            index_id = str(uuid.uuid4())

        indexes_root = os.path.join(index_dir, "indexes")
        os.makedirs(indexes_root, exist_ok=True)
        final_dir = os.path.join(indexes_root, index_id)
        if os.path.exists(final_dir):
            raise FileExistsError(f"Index {index_id} is already present.")

        staging_dir = tempfile.mkdtemp(prefix=f".{index_id}.import-", dir=indexes_root)
        try:
            descriptor_name = (
                "mixvpr_descriptors.npy"
                if str(manifest.get("descriptor_model", "")).lower() == "mixvpr"
                else "megaloc_descriptors.npy"
            )
            file_mapping = {
                "descriptors.npy": descriptor_name,
                "metadata.npz": "metadata.npz",
                "pca_model.pkl": "megaloc_pca.pkl",
                "index_info.txt": "index_info.txt",
            }
            for src_name, dst_name in file_mapping.items():
                if src_name in names:
                    dst_path = os.path.join(staging_dir, dst_name)
                    with zf.open(src_name) as src, open(dst_path, "wb") as dst:
                        shutil.copyfileobj(src, dst, length=16 * 1024 * 1024)

            manifest["index_id"] = index_id
            with open(os.path.join(staging_dir, "manifest.json"), "w", encoding="utf-8") as handle:
                json.dump(manifest, handle, indent=2)

            # Publish only after every file has been extracted successfully.
            os.replace(staging_dir, final_dir)
        except BaseException:
            shutil.rmtree(staging_dir, ignore_errors=True)
            raise

    print("[HUB] Bundle loaded. Ready to search.")
    return manifest


'''
    hub_source = hub_source[:extract_start] + safe_extract + hub_source[extract_end:]
    compile(hub_source, str(hub_file), "exec")

    # Validate all patched Python before touching either packaged file.
    compile(source, str(main_file), "exec")
    compile(hub_source, str(hub_file), "exec")
    if mixvpr_source is not None:
        compile(mixvpr_source, str(mixvpr_file), "exec")

    # Stage both files first. The source checkout is never modified.
    staged = []
    try:
        files_to_write = [(main_file, source), (hub_file, hub_source)]
        if mixvpr_source is not None:
            files_to_write.append((mixvpr_file, mixvpr_source))
        for path, content in files_to_write:
            fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                handle.write(content)
            os.chmod(temporary, stat.S_IMODE(path.stat().st_mode))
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
