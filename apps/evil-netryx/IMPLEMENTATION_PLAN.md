# T+ Loco — implementation and verification plan

Status: active private macOS packaging project on `evil-netryx-ui`. The SwiftUI launcher, isolated Python engine packaging, T+ branding, private data paths, and remote Community Hub disablement are implemented. A successful build and end-to-end regression test on the target Mac are still outstanding.

## Product direction
- Product: **T+ Loco**, the location-intelligence tool in the T+ family.
- Delivery: private macOS app, with a SwiftUI splash/launcher and the existing Python/Tkinter geolocation engine.
- Visual identity: near-black surfaces, restrained blood-red glow, clear readable controls, skippable intro.
- Keep the engine isolated in the packaged app. Never patch the user's source checkout.
- Preserve search, model, matching, coordinate, index, persistence, and local `.netryx` import/export behavior unless a separate change is approved.

## Implemented packaging behavior
- Builds into a temporary staging directory and replaces the previous app only after validation.
- Uses the engine's existing Python 3.10–3.12 virtual environment.
- Checks core local runtime imports, including `huggingface_hub` for MASt3R model downloads; remote Community Hub actions remain disabled.
- Applies branding and data-path edits only to the packaged engine copy.
- Bundles the cached VPR-methods architecture for MixVPR when available; otherwise retains a documented Torch Hub cache fallback.
- Stores app settings, indexes, and MixVPR weights in `~/Library/Application Support/T+ Loco/`.
- Disables the hosted sample demo and remote Community Hub browse/search/download/upload controls; repairs MixVPR descriptor naming/export, synchronizes the selected encoder when loading indexes, rejects empty index builds, and makes bundle import path-safe and staged.
- Recovers compatible legacy 512/4096-dim MixVPR indexes that were stored under the old MegaLoc filename; flags unsupported PCA-reduced legacy indexes for rebuild.
- Serializes calls into the shared MASt3R model, pairs progressive search results with their own region context, clears stale results before a new search, and shuts down prefetch workers after Stage-2 errors.
- Makes local bundle export atomic and preserves an existing destination if export fails; skips incomplete/hidden indexes during discovery and validates metadata before loading.
- Keeps local `.netryx` bundle import/export available and preserves upstream attribution.
- Excludes generated indexes, caches, logs, and MixVPR weights from the app bundle.

## External dependencies and boundaries
T+ Loco is not fully offline. Existing functionality may use Google Street View/map imagery, public model-hosting endpoints (including Hugging Face or PyTorch Hub), and Google Drive for optional MixVPR weights. The private Community Hub namespace and hosted demo are disabled. Do not claim that all upstream network dependencies have been removed.

## Verification still required on the M5 Mac
1. Build and launch from a clean checkout.
2. Confirm the launcher starts the packaged Python interpreter and writes diagnostics to the T+ Loco log.
3. Create an index and confirm it persists after restart.
4. Run photo search and compare ranking/coordinates against the unmodified engine.
5. Verify map tiles, overlays, and result selection.
6. Export and re-import a local `.netryx` bundle.
7. Confirm remote Hub and hosted demo controls are absent and local import/export still works.
8. Test with and without an attached external drive; app data must remain in T+ Loco Application Support.
9. Test interrupted/failed builds and confirm the previous app remains intact.

## Explicit non-goals
- No redesign of the geolocation algorithms, descriptors, models, ranking, coordinate estimation, or index schema.
- No automatic migration or deletion of existing user data.
- No merge to `main` without approval.
- No claim of portability, signing, notarization, or offline operation until separately implemented and tested.
