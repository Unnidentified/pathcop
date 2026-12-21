#!/bin/bash
# Local unified pathp (pathcop + adbpull) build (macOS 11.0+). No Xcode required.
set -euo pipefail
cd "$(dirname "$0")"

SDK=$(xcrun --show-sdk-path 2>/dev/null || echo /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk)
ARCH=$(uname -m)
TARGET="${ARCH}-apple-macos11.0"

rm -rf build pathp.app
mkdir -p build pathp.app/Contents/MacOS pathp.app/Contents/PlugIns

echo "==> extension (${TARGET})"
swiftc -target "$TARGET" -sdk "$SDK" -O -parse-as-library -module-name pathpExtension \
  -emit-object -o build/FinderSync.o \
  Sources/Ext/FinderSync.swift

clang -target "$TARGET" -isysroot "$SDK" -O2 -c \
  -o build/extmain.o Sources/Ext/main.m

swiftc -target "$TARGET" -sdk "$SDK" -O \
  -o build/pathext \
  build/FinderSync.o build/extmain.o \
  -framework Cocoa -framework FinderSync

echo "==> host app (${TARGET})"
swiftc -target "$TARGET" -sdk "$SDK" -O -module-name pathp \
  -o build/pathp \
  Sources/App/main.swift \
  Sources/App/Core/*.swift \
  Sources/App/Shared/Adb/*.swift \
  Sources/App/Modules/Pathcop/*.swift \
  Sources/App/Modules/AdbPull/*.swift \
  Sources/App/Modules/AdbPush/*.swift \
  Sources/App/Modules/Config/*.swift \
  -framework Cocoa -framework ServiceManagement -framework UniformTypeIdentifiers

echo "==> bundle"
mkdir -p pathp.app/Contents/PlugIns/pathp.appex/Contents/MacOS
mkdir -p pathp.app/Contents/PlugIns/pathp.appex/Contents/Resources
mkdir -p pathp.app/Contents/Resources
cp build/pathp pathp.app/Contents/MacOS/
cp build/pathext pathp.app/Contents/PlugIns/pathp.appex/Contents/MacOS/pathext
cp Sources/Ext/Info.plist pathp.app/Contents/PlugIns/pathp.appex/Contents/Info.plist
cp Sources/App/Info.plist pathp.app/Contents/Info.plist
cp Resources/AppIcon*.icns pathp.app/Contents/Resources/
cp Resources/MenuBarIcon*.png pathp.app/Contents/Resources/
cp Resources/Assets.car pathp.app/Contents/Resources/
cp PkgInfo pathp.app/Contents/ 2>/dev/null || printf 'APPL????' > pathp.app/Contents/PkgInfo

codesign -s - -f --entitlements "$(pwd)/Resources/ext.entitlements" pathp.app/Contents/PlugIns/pathp.appex
codesign -s - -f pathp.app
codesign -v --deep --strict pathp.app

du -sh pathp.app
echo "OK -> ./pathp.app"
echo "Install: cp -R pathp.app /Applications/ && open /Applications/pathp.app"
echo "Then: System Settings > General > Login Items & Extensions > Finder Extensions > enable pathp"
echo "Then: killall Finder"
