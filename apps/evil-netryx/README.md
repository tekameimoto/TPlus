# T+ Loco (private macOS build)

T+ Loco is the private T+ branded macOS packaging and presentation layer for an authorized local visual-geolocation engine.

## Current architecture
- Native SwiftUI launcher with the black/blood-red T+ Loco identity and skippable intro.
- Original Python/Tkinter engine runs as a separate process.
- The build copies the engine into the app and applies T+ Loco-only presentation and path integration to that copy. The source checkout is not edited.
- Geolocation, matching, model architecture, coordinate ranking, index formats, and local .netryx import/export remain unchanged.

## Build
Requirements: macOS 13+, Xcode Command Line Tools, and an engine checkout with its setup completed.

```sh
TPLUS_LOCO_ENGINE_DIR="$HOME/Developer/Netryx-Astra-V2-Geolocation-Tool" bash ./Packaging/build_app.sh
```

The output is `T+ Loco.app` at the T+ repository root. Runtime diagnostics are written to `~/Library/Application Support/T+ Loco/loco.log`. The builder:
- Removes the previous app bundle before rebuilding, preventing nested/stale copies.
- Excludes Git metadata, caches, logs, and the source checkout's generated index data.
- Requires the existing Python virtual environment and validates Python/Tkinter/PyTorch/core imports.
- Copies a sibling MASt3R checkout when present.
- Patches only the packaged copy for T+ Loco branding and writable data paths.

## Data and settings
Indexes, settings, and optional MixVPR weights are stored under:

`~/Library/Application Support/T+ Loco/`

This prevents writes into the read-only app bundle and keeps T+ Loco settings separate from the source app's settings. The user's source checkout and its existing data are not modified or deleted. Existing indexes are not automatically migrated; import them through the app's supported local bundle workflow or copy them after backing them up.

## Network boundaries
No original developer-owned private API endpoint was identified in the reviewed files. The app still needs third-party services for its existing online features:
- Google Maps/Street View endpoints for panorama discovery and image tiles.
- Hugging Face for the optional Community Hub and MASt3R model weights.
- The upstream MegaLoc model repository through PyTorch Hub on first model download.
- Google Drive for optional MixVPR weights.

The packaged T+ Loco build disables the upstream sample demo and remote Community Hub browse/search/download/upload actions, so it does not contact the original hosted community namespace. Local index creation and local .netryx import/export remain enabled. Google Street View and upstream model-hosting services remain external dependencies because the geolocation pipeline requires their public data/model endpoints.

## Runtime note
This is a private same-Mac build, not yet a portable or notarized distribution. The copied Python virtual environment may contain machine-specific interpreter paths. The app must be built and tested on the Mac that will run it. Model downloads may still be required on first use.

## Status
Source changes are prepared on the `evil-netryx-ui` branch. A successful macOS build and end-to-end geolocation regression test are still required.
