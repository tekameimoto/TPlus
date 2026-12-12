# T+ Loco (private macOS build)

T+ Loco is the T+ location-intelligence app. It uses a SwiftUI launcher and an isolated packaged copy of the authorized Python/Tkinter geolocation engine.

## Architecture and preservation
- The launcher starts the packaged Python engine as a separate process.
- The builder patches only the packaged copy; it never edits the source engine checkout.
- Geolocation, matching, model architecture, coordinate ranking, index formats, and local `.netryx` import/export are intended to remain unchanged.
- The legacy folder name `apps/evil-netryx` is retained for repository compatibility; the product and app bundle are named **T+ Loco**.

## Build

Requirements: macOS 13+, Xcode Command Line Tools, and a prepared engine checkout with Python 3.10–3.12.

From the TPlus repository root:

```sh
TPLUS_LOCO_ENGINE_DIR="$HOME/Developer/Netryx-Astra-V2-Geolocation-Tool" bash ./apps/evil-netryx/Packaging/build_app.sh
```

The output is `T+ Loco.app` at the T+ repository root. Runtime diagnostics are written to `~/Library/Application Support/T+ Loco/loco.log`.

The builder:
- Builds in a staging directory and preserves the previous app unless the new bundle passes validation.
- Checks Python/Tkinter/PyTorch dependencies and `huggingface_hub` for MASt3R model downloads. No Community Hub account or user token is required.
- Excludes Git metadata, generated index data, caches, logs, and MixVPR weights from the app bundle.
- Copies a sibling MASt3R checkout when present, excluding large local checkpoints so model weights can use the normal Hugging Face cache.
- Bundles cached VPR-methods source for MixVPR when available, so the encoder does not depend on a mutable Torch Hub source checkout.
- Patches only the staged engine copy, then syntax-checks the engine, local bundle helpers, and MixVPR module before validating the app bundle plist.

## Data and settings

Indexes, settings, and optional MixVPR weights use:

`~/Library/Application Support/T+ Loco/`

The packaged engine no longer falls back to the old external-drive path or writes app data beside its source. The source checkout and its existing data are not modified or deleted. Existing indexes are not automatically migrated; use local `.netryx` import/export or back up and copy data deliberately.

## Network boundaries

The packaged build disables the upstream hosted sample demo and remote Community Hub browse/search/download/upload actions. Index creation now writes encoder-specific descriptor filenames, avoids applying MegaLoc PCA rules to MixVPR, synchronizes the active encoder when an index is loaded, and refuses to publish an empty index. Local `.netryx` export supports both MegaLoc and MixVPR; imports validate required files, sanitize index IDs, and publish extracted indexes only after a complete successful extraction. Exports are staged and atomically replace the destination only after the archive is complete. Legacy 512/4096-dim MixVPR indexes stored under the old MegaLoc filename are recognized; older PCA-reduced legacy indexes must be rebuilt.

T+ Loco is not fully offline. Depending on the selected model and workflow, it may still use Google Street View/map imagery, Hugging Face or PyTorch Hub model downloads, and Google Drive for optional MixVPR weights. These are third-party service dependencies, not the original Community Hub feature.

**Import safety:** only import `.netryx` files from sources you trust. Imports reject duplicate ZIP entries, unexpected members, symbolic links, oversized manifests, and bundles that exceed available disk space. Legacy index metadata can contain NumPy object arrays, which use Python pickle during normal engine loading; these checks do not make arbitrary untrusted bundles safe.

## Runtime limitations

This remains a private same-Mac build. The copied Python virtual environment may contain machine-specific interpreter paths. The app is not yet claimed to be portable, signed, notarized, or regression-tested on the target Mac. First use may require model downloads.

## Status

Changes are prepared on `evil-netryx-ui`. A successful build and end-to-end geolocation regression test on the M5 Mac are still required.
