# EVIL T+ Netryx — implementation plan

Status: planning branch; no application or engine code changed.

## Approved product direction
- Product name: EVIL T+ Netryx
- Delivery: standalone macOS app
- Architecture: hybrid front end + original Python Netryx engine
- Visual direction: intense blood-red glow on near-black; frightening atmosphere, restrained layout
- Intro: animated logo sequence with a visible skip action
- Functional constraint: preserve Netryx behavior and data formats exactly
- Change boundary: no engine, model, matching, coordinate, indexing, import/export, or Community Hub changes without separate approval

## Repository findings

### T+ host constraints
The current T+ v0.9.0 compiler translates supported T+ programs to C++17 native executables. Its documented standard library does not currently provide arbitrary Python imports, a subprocess/process-launch API, or a full native macOS GUI toolkit. Its raylib-backed graphics API is intended for basic game windows, not a polished desktop application shell.

Therefore, a true macOS app shell cannot currently be implemented in T+ alone without expanding T+ itself. Expanding the compiler or standard library is outside this project's approved scope.

### Netryx engine constraints
Netryx Astra V2 is a Python desktop app with a Tkinter interface and a substantial ML stack (MegaLoc, MASt3R, PyTorch, OpenCV and related dependencies). Its setup script expects Python 3.10–3.12 with Tk and installs a separate MASt3R checkout and model weights. The engine and its model/index behavior must remain unchanged.

The upstream repository currently has no LICENSE file in its root or repository tree. A README badge says MIT, but a badge alone does not grant reuse rights. Do not copy, bundle, modify, or redistribute upstream source or model assets until permission/license terms are confirmed.

## Proposed isolated app structure
Once reuse permission is confirmed, add a new app directory without touching the T+ compiler or Netryx engine:
- apps/evil-netryx/ — independent macOS app project
- apps/evil-netryx/Launcher/ — native macOS shell, splash, and minimal controls
- apps/evil-netryx/Backend/ — integration/launch adapter only; no copied engine code
- apps/evil-netryx/Packaging/ — app bundle and signing/build scripts
- apps/evil-netryx/README.md — build/run instructions and attribution
- apps/evil-netryx/THIRD_PARTY_NOTICES.md — licenses and notices for every bundled dependency

The native macOS shell is proposed because the existing T+ compiler cannot currently provide the required desktop window and process-launch integration. This keeps the T+ language/compiler untouched and lets the existing Python engine remain a separate process.

## UI specification
- One simple main window with a clear image drop/select area.
- A compact action area for the existing Netryx search/index workflows.
- Existing result/map/index screens remain functionally equivalent; only presentation is restyled.
- Near-black surfaces, deep blood-red highlights, restrained glow, high-contrast readable text.
- Avoid clutter, extra panels, decorative dashboards, or invented features.
- Splash sequence: T+ logo fade-in, horns reveal, red/black transformation burst, EVIL T+ title, then main window. Skip is available immediately.

## Non-negotiable preservation checks
Before release, compare behavior against the unmodified upstream version:
- photo search and result ranking
- map pins, match overlays, and coordinate output
- index creation, selection, and persistence
- .netryx import/export
- Community Hub interactions
- settings and existing user data locations

No changes to those behaviors are in scope.

## Gate before implementation
1. Confirm upstream permission/license terms for Netryx source and bundled assets.
2. Confirm the native macOS shell approach (SwiftUI is the recommended implementation).
3. Then implement only the isolated app shell and visual layer; keep the engine untouched.