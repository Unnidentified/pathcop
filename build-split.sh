#!/bin/bash
# Split-arch builds for pathp (pathcop + adbpull).
# arm64 floor 11.0 = first macOS on Apple Silicon. x86_64 floor 11.0 =
# Big Sur runs Intel Macs back to 2013, and 11.0 is the lowest version
# with SF Symbols and UniformTypeIdentifiers.
set -euo pipefail
cd "$(dirname "$0")"
SDK=$(xcrun --show-sdk-path)

build_one() {
  ARCH=$1     # arm64 | x86_64
  MINVER=$2   # 11.0
  OUT=$3      # pathp-arm.app | pathp-intel.app
  TARGET="${ARCH}-apple-macos${MINVER}"
  echo "==> ${ARCH} (macOS ${MINVER}+) -> ${OUT}"
  rm -rf "build-${ARCH}" "${OUT}"
  mkdir -p "build-${ARCH}" "build-${ARCH}/src"

  cp Sources/Ext/FinderSync.swift "build-${ARCH}/src/"
  cp Sources/App/main.swift "build-${ARCH}/src/main.swift"
  mkdir -p "build-${ARCH}/src/Core" \
    "build-${ARCH}/src/Shared/Adb" \
    "build-${ARCH}/src/Modules/Pathcop" \
    "build-${ARCH}/src/Modules/AdbPull" \
    "build-${ARCH}/src/Modules/AdbPush" \
    "build-${ARCH}/src/Modules/Config"
  cp Sources/App/Core/*.swift "build-${ARCH}/src/Core/"
  cp Sources/App/Shared/Adb/*.swift "build-${ARCH}/src/Shared/Adb/"
  cp Sources/App/Modules/Pathcop/*.swift "build-${ARCH}/src/Modules/Pathcop/"
  cp Sources/App/Modules/AdbPull/*.swift "build-${ARCH}/src/Modules/AdbPull/"
  cp Sources/App/Modules/AdbPush/*.swift "build-${ARCH}/src/Modules/AdbPush/"
  cp Sources/App/Modules/Config/*.swift "build-${ARCH}/src/Modules/Config/"

  swiftc -target "$TARGET" -sdk "$SDK" -O -parse-as-library -module-name pathpExtension \
    -emit-object -o "build-${ARCH}/FinderSync.o" \
    "build-${ARCH}/src/FinderSync.swift"

  clang -target "$TARGET" -isysroot "$SDK" -O2 -c \
    -o "build-${ARCH}/extmain.o" Sources/Ext/main.m

  swiftc -target "$TARGET" -sdk "$SDK" -O \
    -o "build-${ARCH}/pathext" \
    "build-${ARCH}/FinderSync.o" "build-${ARCH}/extmain.o" \
    -framework Cocoa -framework FinderSync

  swiftc -target "$TARGET" -sdk "$SDK" -O -module-name pathp \
    -o "build-${ARCH}/pathp" \
    "build-${ARCH}/src/main.swift" \
    "build-${ARCH}/src/Core/"*.swift \
    "build-${ARCH}/src/Shared/Adb/"*.swift \
    "build-${ARCH}/src/Modules/Pathcop/"*.swift \
    "build-${ARCH}/src/Modules/AdbPull/"*.swift \
    "build-${ARCH}/src/Modules/AdbPush/"*.swift \
    "build-${ARCH}/src/Modules/Config/"*.swift \
    -framework Cocoa -framework ServiceManagement -framework UniformTypeIdentifiers

  mkdir -p "${OUT}/Contents/MacOS"
  mkdir -p "${OUT}/Contents/PlugIns/pathp.appex/Contents/MacOS"
  mkdir -p "${OUT}/Contents/PlugIns/pathp.appex/Contents/Resources"
  mkdir -p "${OUT}/Contents/Resources"
  cp "build-${ARCH}/pathp" "${OUT}/Contents/MacOS/"
  cp "build-${ARCH}/pathext" "${OUT}/Contents/PlugIns/pathp.appex/Contents/MacOS/pathext"
  cp Sources/Ext/Info.plist "${OUT}/Contents/PlugIns/pathp.appex/Contents/Info.plist"
  cp Sources/App/Info.plist "${OUT}/Contents/Info.plist"
  cp Resources/AppIcon*.icns "${OUT}/Contents/Resources/"
  cp Resources/MenuBarIcon*.png "${OUT}/Contents/Resources/"
  cp Resources/Assets.car "${OUT}/Contents/Resources/"
  printf 'APPL????' > "${OUT}/Contents/PkgInfo"

  codesign -s - -f --entitlements "$(pwd)/Resources/ext.entitlements" "${OUT}/Contents/PlugIns/pathp.appex"
  codesign -s - -f "${OUT}"
  codesign -v --deep --strict "${OUT}"

  lipo -info "${OUT}/Contents/MacOS/pathp" "${OUT}/Contents/PlugIns/pathp.appex/Contents/MacOS/pathext"
  du -sh "${OUT}"
}

build_one arm64 11.0 pathp-arm.app
build_one x86_64 11.0 pathp-intel.app
echo "DONE"
