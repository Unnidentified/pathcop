#!/bin/bash
# Render Casks/pathcop.rb for Unnidentified/homebrew-tap from SHA256SUMS.txt
# or explicit arguments:
#   ./scripts/render-cask.sh [version] [arm64-sha256] [intel-sha256]
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION="${1:-$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' Sources/App/Info.plist)}"
ARM_SHA="${2:-}"
INTEL_SHA="${3:-}"

if [ -z "${ARM_SHA}" ] || [ -z "${INTEL_SHA}" ]; then
  if [ ! -f SHA256SUMS.txt ]; then
    echo "SHA256SUMS.txt not found. Run ./release.sh first or pass version, arm64 sha, and intel sha." >&2
    exit 1
  fi
  ARM_SHA=$(awk -v f="pathcop-${VERSION}-arm64.dmg" '$2 == f { print $1 }' SHA256SUMS.txt)
  INTEL_SHA=$(awk -v f="pathcop-${VERSION}-intel.dmg" '$2 == f { print $1 }' SHA256SUMS.txt)
fi

if [ -z "${ARM_SHA}" ] || [ -z "${INTEL_SHA}" ]; then
  echo "Could not resolve both arm64 and intel SHA-256 hashes for version ${VERSION}." >&2
  exit 1
fi

cat <<EOF
cask "pathcop" do
  version "${VERSION}"

  on_arm do
    sha256 "${ARM_SHA}"

    url "https://github.com/Unnidentified/pathcop/releases/download/#{version}/pathcop-#{version}-arm64.dmg"
  end
  on_intel do
    sha256 "${INTEL_SHA}"

    url "https://github.com/Unnidentified/pathcop/releases/download/#{version}/pathcop-#{version}-intel.dmg"
  end

  name "pathcop"
  desc "Finder context menu utility bundled with adbpull Android transfer"
  homepage "https://github.com/Unnidentified/pathcop"

  depends_on macos: ">= :big_sur"

  app "pathcop.app"

  uninstall quit: "com.gefaass.pathcop"

  zap trash: [
    "~/Library/Application Support/pathcop",
    "~/Library/Preferences/com.gefaass.pathcop.plist",
  ]

  caveats <<~EOS
    pathcop is ad-hoc signed (not notarized). If macOS blocks the first launch, run:
      xattr -cr /Applications/pathcop.app

    To enable the Finder right-click menu:
      System Settings > General > Login Items & Extensions > Finder Extensions > pathcop

    For the bundled adbpull window, install Android Platform Tools if you do not have adb yet:
      brew install --cask android-platform-tools

    Note: Renaming the repository and pathcop.app bundle for the unified app is still pending.
  EOS
end
EOF
