#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT_ROOT="$(cd "$ROOT/../.." && pwd)"
SOURCE_DIR="${NETRYX_SOURCE_DIR:-}"
if [[ -z "$SOURCE_DIR" || ! -f "$SOURCE_DIR/test_super.py" ]]; then
  echo "Set NETRYX_SOURCE_DIR to your authorized Netryx checkout."
  exit 1
fi
APP="$PROJECT_ROOT/EVIL T+ Netryx.app"
CONTENTS="$APP/Contents"
mkdir -p "$CONTENTS/MacOS" "$CONTENTS/Resources"
swiftc "$ROOT/Launcher/EVILNetryxLauncher.swift" -framework SwiftUI -framework AppKit -o "$CONTENTS/MacOS/EVILNetryxLauncher"
cp -R "$SOURCE_DIR" "$CONTENTS/Resources/NetryxEngine"
if [[ -d "$(dirname "$SOURCE_DIR")/mast3r" ]]; then
  cp -R "$(dirname "$SOURCE_DIR")/mast3r" "$CONTENTS/Resources/mast3r"
fi
cat > "$CONTENTS/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>EVILNetryxLauncher</string>
<key>CFBundleIdentifier</key><string>work.teka.evil-netryx</string>
<key>CFBundleName</key><string>EVIL T+ Netryx</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>0.1.0</string>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
echo "Built: $APP"
echo "Python dependencies and model weights must already exist in the engine checkout."
