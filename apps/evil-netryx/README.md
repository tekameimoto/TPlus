# EVIL T+ Netryx (private macOS build)

An isolated macOS launcher and UI-branding layer for the user's authorized private Netryx Astra V2 installation.

## Current scope
- SwiftUI splash with blood-red/black T+ identity, horn mark, glow, and skip.
- Launches the original test_super.py entry point as a separate process.
- Optional presentation-only patch for the existing Tkinter window.
- No changes to geolocation, models, ranking, coordinates, indexing, data formats, or Community Hub behavior.

## Build
Requirements: macOS 13+, Xcode Command Line Tools, Swift compiler, and an existing Netryx checkout with dependencies installed.

Build with:
```sh
NETRYX_SOURCE_DIR="$HOME/Developer/Netryx-Astra-V2-Geolocation-Tool" bash ./Packaging/build_app.sh
```

The app bundle is created at the T+ repository root as EVIL T+ Netryx.app. The launcher expects a working environment at NetryxEngine/venv/bin/python; otherwise it falls back to python3 on PATH. Model weights and MASt3R dependencies must already be installed.

## Apply the approved Tkinter visual theme
```sh
python3 /path/to/TPlus/apps/evil-netryx/Packaging/patch_netryx_ui.py ./test_super.py
```
The patch makes a timestamped backup, then changes only UI palette constants, window title, and header brand. It does not touch engine logic.

## Integration note
The first pass opens the original Tkinter Netryx window after the SwiftUI splash. The splash is a launcher, not a replacement for the main window. A simpler visual layout can be designed next while retaining all existing controls and workflows, then regression-tested.

## Status
Prototype source only. Not yet built or tested on the user's Mac. No Netryx source files have been changed by this repository commit.
