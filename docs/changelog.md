# Changelog

All notable releases of `pathp` (formerly `pathcop`), newest first.

## 2.1

Renamed the unified app and repository from `pathcop` to `pathp` ("path, paste": copy from a place, place in another) and shipped adaptive Bauhaus dark and light app icons (`macOS 11.0+`, `arm64` and `x86_64`).

Changes:
- Renamed app bundle and identifiers to `pathp.app` (`com.gefaass.pathp` and `com.gefaass.pathp.ext`) with automatic migration from legacy `pathcop` prefs and `adbpull.*` UserDefaults
- Bundled the Bauhaus dark (`04 Slate Minimal`) and light (`08 03 slate screen`) app icons with automatic macOS Light/Dark switching (`Auto` default) plus an `Auto` / `Dark` / `Light` toggle
- Archived all Bauhaus icon design rounds, contact sheets, and Python generator scripts under `assets/icons/` with full documentation in `docs/icons.md`
- Updated Homebrew tap cask to `brew install --cask Unnidentified/tap/pathp`

## 2.0

First unified release bundling both `pathcop` (Finder context menu) and `adbpull` (Android `adb` folder/file transfer with SHA-256 verification) inside a single native macOS app (`macOS 11.0+`, `arm64` and `x86_64`).

Changes:
- Unified single-process app with independent windows for `adbpull` and `pathcop`
- Updated menu bar menu (`adbpull`, `pathcop`, separator, `Quit both`) keeping the existing icon
- Finder-style expandable list browser for Android folders and files, NTFS filename warnings, free-space checks, and sequential destination SHA-256 verification
- Sandboxed FinderSync extension preserved untouched with external volume support
- Added `SHA256SUMS.txt` checksums and Homebrew cask support

## 1.3

The Finder menu now works on external volumes: external drives, USB sticks, SD cards, disk images and network shares, not just the startup disk. Drives mounted or ejected while pathcop is running are picked up live, no relaunch needed.
