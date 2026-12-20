# Handoff

Current-state maintainer runbook. Read this before working on the repo.

## What this is

Unified native macOS utility (`com.gefaass.pathcop` + `com.gefaass.pathcop.ext`) shipping two tools inside one app bundle with independent windows and a shared menu bar menu (`adbpull`, `pathcop`, `Quit both`):

- **pathcop**: sandboxed Finder Sync extension adding **Copy Path**, **Copy Tree**, **Copy Contents**, and **Copy Filename** to Finder's context menu.
- **adbpull**: Android folder and file transfer window over local `adb`, with a Finder-style expandable browser, preflight free-space and NTFS checks, and optional SHA-256 verification.

Built directly with `swiftc` and `clang`, no Xcode project and no third-party dependencies.

## Current state

- Version `2.0` (`CFBundleVersion` `5`), macOS `11.0+` on both `arm64` and `x86_64`.
- Pending renames:
  - Repository rename (`Unnidentified/pathcop`) is **pending**.
  - `.app` bundle rename (`pathcop.app`, `pathcop-arm.app`, `pathcop-intel.app`, and cask token `pathcop`) is **pending**.
- Full technical detail lives in [architecture.md](architecture.md). Other docs: [install.md](install.md), [limitations.md](limitations.md), [troubleshooting.md](troubleshooting.md), [releasing.md](releasing.md).

## Rules

- Follow [CONTRIBUTING.md](../CONTRIBUTING.md). Short conventional commits, squash merge, no em dashes, en dashes, or emoji anywhere.
- Keep `macOS 11.0` compatibility in `build.sh`, `build-split.sh`, `release.sh`, and both `Info.plist` files. Gate newer APIs with `#available`.
- Keep all `adb` subprocess execution inside the host app (`Sources/App/AdbPull/`), never inside the sandboxed Finder extension (`Sources/Ext/`).
- Keep right-click menu handling fast and non-blocking (no per-volume `stat()` or symlink resolution) and keep the safety caps in `FinderSync.swift`.
- Never delete or modify source files on the Android device, never silently rename NTFS-unfriendly filenames, and keep destination SHA-256 hashing single-stream sequential.
- Keep pure `adbpull` parsing, NTFS scanning, pull planning, and manifest comparison in `Sources/App/AdbPull/CoreLogic.swift` covered by `Tests/run-tests.swift`.
- Bump `CFBundleShortVersionString`, `CFBundleVersion`, `release.sh`, and `README.md` links together for every release, then update `Unnidentified/homebrew-tap`.

## Releasing

Use `./release.sh --publish` locally on macOS (or run the **Build** workflow on GitHub with `release` ticked), then update `Casks/pathcop.rb` in `Unnidentified/homebrew-tap` using `./scripts/render-cask.sh`. See [releasing.md](releasing.md).
