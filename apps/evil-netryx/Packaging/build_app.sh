#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT_ROOT="$(cd "$ROOT/../.." && pwd)"
SOURCE_DIR="${TPLUS_LOCO_ENGINE_DIR:-}"
if [[ -z "$SOURCE_DIR" || ! -f "$SOURCE_DIR/test_super.py" ]]; then
  echo "Set TPLUS_LOCO_ENGINE_DIR to your authorized engine checkout." >&2
  exit 1
fi
SOURCE_DIR="$(cd "$SOURCE_DIR" && pwd)"
PYTHON="$SOURCE_DIR/venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  echo "Missing $PYTHON. Run the engine setup first; Python 3.10–3.12 is required." >&2
  exit 1
fi
for required_file in netryx_hub.py mixvpr_utils.py; do
  if [[ ! -f "$SOURCE_DIR/$required_file" ]]; then
    echo "Missing required engine module: $required_file" >&2
    exit 1
  fi
done

# Hugging Face Hub remains a model-weight transport for MASt3R; this does not
# enable the disabled Netryx Community Hub feature or require a user token.
"$PYTHON" -c 'import sys, tkinter, torch, torchvision, PIL, numpy, cv2, aiohttp, tkintermapview, sklearn, requests, huggingface_hub, safetensors, einops, timm; assert (3,10) <= sys.version_info[:2] <= (3,12), sys.version; print("Runtime check passed:", sys.version.split()[0])'

APP="$PROJECT_ROOT/T+ Loco.app"
STAGE_ROOT="$(mktemp -d "$PROJECT_ROOT/.tplus-loco-build.XXXXXX")"
STAGED_APP="$STAGE_ROOT/T+ Loco.app"
BACKUP="$PROJECT_ROOT/.T+ Loco.previous.$$"
CONTENTS="$STAGED_APP/Contents"
RESOURCES="$CONTENTS/Resources"
ENGINE="$RESOURCES/TPlusLocoEngine"
MAST3R_SOURCE="$(dirname "$SOURCE_DIR")/mast3r"
TORCH_HUB_DIR="$("$PYTHON" -c 'import torch; print(torch.hub.get_dir())')"
VPR_SOURCE="$TORCH_HUB_DIR/gmberton_VPR-methods-evaluation_master"


cleanup() {
  if [[ -d "$BACKUP" && ! -e "$APP" ]]; then
    mv "$BACKUP" "$APP" || true
  fi
  rm -rf "$STAGE_ROOT"
}
trap cleanup EXIT

mkdir -p "$CONTENTS/MacOS" "$RESOURCES"

# Build in staging. The last known-good app is left untouched until validation passes.
swiftc -parse-as-library -target arm64-apple-macosx13.0 "$ROOT/Launcher/EVILNetryxLauncher.swift" -framework SwiftUI -framework AppKit -o "$CONTENTS/MacOS/TPlusLocoLauncher"

rsync -a \
  --exclude='.git/' --exclude='__pycache__/' --exclude='*.pyc' \
  --exclude='.DS_Store' --exclude='netryx_data/' --exclude='models_mixvpr/' \
  --exclude='installer.log' --exclude='*.log' --exclude='*.pre-evil-*' \
  "$SOURCE_DIR/" "$ENGINE/"

if [[ -d "$VPR_SOURCE/vpr_models" ]]; then
  rsync -a --exclude='.git/' --exclude='__pycache__/' --exclude='*.pyc' \
    --exclude='checkpoints/' --exclude='*.pth' --exclude='*.pt' --exclude='*.ckpt' \
    --exclude='.pytest_cache/' --exclude='datasets/' "$VPR_SOURCE/" "$RESOURCES/vpr-methods/"
else
  echo "Warning: MixVPR architecture is not in the Torch Hub cache; MixVPR will need its setup download." >&2
fi

if [[ -d "$MAST3R_SOURCE/mast3r" && -d "$MAST3R_SOURCE/dust3r" ]]; then
  rsync -a --exclude='.git/' --exclude='__pycache__/' --exclude='*.pyc' \
    --exclude='checkpoints/' --exclude='*.pth' "$MAST3R_SOURCE/" "$RESOURCES/mast3r/"
else
  echo "Warning: sibling MASt3R checkout not found; MASt3R-based matching may require setup." >&2
fi

TPLUS_LOCO_BUILD_STAGING=1 "$PYTHON" "$ROOT/Packaging/prepare_engine.py" "$ENGINE"
"$PYTHON" -c 'import ast, pathlib; p=pathlib.Path(r"'"$ENGINE"'/test_super.py"); ast.parse(p.read_text(encoding="utf-8")); print("Packaged engine syntax check passed.")'
"$PYTHON" -m py_compile "$ENGINE/test_super.py"
"$PYTHON" -m py_compile "$ENGINE/mixvpr_utils.py" "$ENGINE/netryx_hub.py"
find "$ENGINE" -type d -name __pycache__ -prune -exec rm -rf {} +

cat > "$CONTENTS/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>TPlusLocoLauncher</string>
<key>CFBundleIdentifier</key><string>work.teka.tplus-loco</string>
<key>CFBundleName</key><string>T+ Loco</string>
<key>CFBundleDisplayName</key><string>T+ Loco</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>0.2.1</string>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST

plutil -lint "$CONTENTS/Info.plist" >/dev/null
test -x "$CONTENTS/MacOS/TPlusLocoLauncher"
test -x "$ENGINE/venv/bin/python"
test -f "$ENGINE/test_super.py"

# Swap only after the complete staged bundle passes validation; restore on failure.
if [[ -e "$APP" ]]; then
  mv "$APP" "$BACKUP"
fi
if ! mv "$STAGED_APP" "$APP"; then
  if [[ -e "$BACKUP" ]]; then mv "$BACKUP" "$APP"; fi
  echo "Could not install staged app; previous app restored." >&2
  exit 1
fi
rm -rf "$BACKUP"
BACKUP=""

echo "Built: $APP"
echo "User data: ~/Library/Application Support/T+ Loco"
echo "Private same-Mac build; the copied Python venv may contain machine-specific paths."
