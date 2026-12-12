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
  echo "Missing $PYTHON. Run the engine setup first; this build requires its Python 3.10–3.12 environment." >&2
  exit 1
fi
"$PYTHON" -c 'import sys, tkinter, torch, torchvision, PIL, numpy, cv2, aiohttp, tkintermapview, sklearn, requests, huggingface_hub, safetensors, einops, timm; assert (3,10) <= sys.version_info[:2] <= (3,12), sys.version; print("Runtime check passed:", sys.version.split()[0])'

APP="$PROJECT_ROOT/T+ Loco.app"
CONTENTS="$APP/Contents"
RESOURCES="$CONTENTS/Resources"
ENGINE="$RESOURCES/TPlusLocoEngine"
MAST3R_SOURCE="$(dirname "$SOURCE_DIR")/mast3r"

# Always rebuild from a clean bundle; never nest stale copies.
rm -rf "$APP"
mkdir -p "$CONTENTS/MacOS" "$RESOURCES"

swiftc "$ROOT/Launcher/EVILNetryxLauncher.swift" -framework SwiftUI -framework AppKit -o "$CONTENTS/MacOS/TPlusLocoLauncher"

# Copy only runtime files. Keep the existing venv for this same-Mac private build,
# but exclude repository metadata, generated data, caches, and installer logs.
rsync -a \
  --exclude='.git/' --exclude='__pycache__/' --exclude='*.pyc' \
  --exclude='.DS_Store' --exclude='netryx_data/' --exclude='installer.log' \
  --exclude='*.pre-evil-*' \
  "$SOURCE_DIR/" "$ENGINE/"

if [[ -d "$MAST3R_SOURCE/mast3r" && -d "$MAST3R_SOURCE/dust3r" ]]; then
  rsync -a --exclude='.git/' --exclude='__pycache__/' --exclude='*.pyc' "$MAST3R_SOURCE/" "$RESOURCES/mast3r/"
else
  echo "Warning: MASt3R checkout not found beside the engine. MASt3R matching will need its normal model/dependency setup." >&2
fi

python3 "$ROOT/Packaging/prepare_engine.py" "$ENGINE"

cat > "$CONTENTS/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>TPlusLocoLauncher</string>
<key>CFBundleIdentifier</key><string>work.teka.tplus-loco</string>
<key>CFBundleName</key><string>T+ Loco</string>
<key>CFBundleDisplayName</key><string>T+ Loco</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>0.2.0</string>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST

echo "Built: $APP"
echo "User data: ~/Library/Application Support/T+ Loco"
echo "This is a private same-Mac build; the Python venv is not a portable runtime."
