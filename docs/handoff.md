# Handoff

Current-state maintainer runbook. Read this before working on the repo.

## What this is

**pathp** ("path, paste": copy from a place, place in another) is a unified native macOS utility (`com.gefaass.pathp` + `com.gefaass.pathp.ext`) shipping isolated internal modules inside one app bundle with independent windows and a shared menu bar menu (`adbpull`, `pathcop`, separator, `Config`, `Quit both`):

- **pathcop** (`Sources/App/Modules/Pathcop/`): sandboxed Finder Sync extension adding **Copy Path**, **Copy Tree**, **Copy Contents**, and **Copy Filename** to Finder's context menu.
- **adbpull** (`Sources/App/Modules/AdbPull/`): Android folder and file transfer window over local `adb`, with a Finder-style expandable browser, preflight free-space and NTFS checks, and optional SHA-256 verification.
- **Config** (`Sources/App/Modules/Config/`): standalone `Config` window (`App icon`: `Auto` / `Dark` / `Light`, `Start on login`) and adaptive Dock icon manager.

Built directly with `swiftc` and `clang`, no Xcode project and no third-party dependencies.

## Current state

- Version `2.2` (`CFBundleVersion` `7`), macOS `11.0+` on both `arm64` and `x86_64`.
- Renamed cleanly from `pathcop` to `pathp` (`pathp.app`, `pathp-arm.app`, `pathp-intel.app`, `com.gefaass.pathp`, `com.gefaass.pathp.ext`, Homebrew cask `Unnidentified/tap/pathp`), with automatic migration from legacy `pathcop/prefs.json` and `com.gefaass.pathcop` `adbpull.*` defaults.
- Adaptive dark (`04 Slate Minimal`) and light (`08 03 slate screen`) Bauhaus app icons bundled in `Resources/` (`AppIcon.icns`, `AppIconDark.icns`, `AppIconLight.icns`, `Assets.car`) with automatic macOS theme switching, Dock dark-icon preservation, and a standalone `Config` window (`Auto` / `Dark` / `Light`, `Start on login`).
- Full technical detail lives in [architecture.md](architecture.md). Other docs: [icons.md](icons.md), [install.md](install.md), [limitations.md](limitations.md), [troubleshooting.md](troubleshooting.md), [releasing.md](releasing.md), [changelog.md](changelog.md).

## Rules

- Follow [CONTRIBUTING.md](../CONTRIBUTING.md). Short conventional commits, squash merge, no em dashes, en dashes, or emoji anywhere.
- Keep `macOS 11.0` compatibility in `build.sh`, `build-split.sh`, `release.sh`, and both `Info.plist` files. Gate newer APIs with `#available`.
- Keep modules under `Sources/App/Modules/` isolated behind `AppModule` in `Sources/App/Core/`.
- Keep all `adb` subprocess execution inside the host app (`Sources/App/Modules/AdbPull/`), never inside the sandboxed Finder extension (`Sources/Ext/`).
- Keep right-click menu handling fast and non-blocking (no per-volume `stat()` or symlink resolution) and keep the safety caps in `FinderSync.swift`.
- Never delete or modify source files on the Android device, never silently rename NTFS-unfriendly filenames, and keep destination SHA-256 hashing single-stream sequential.
- Keep pure `adbpull` parsing, NTFS scanning, pull planning, and manifest comparison in `Sources/App/Modules/AdbPull/CoreLogic.swift` covered by `Tests/run-tests.swift`.
- Bump `CFBundleShortVersionString`, `CFBundleVersion`, `release.sh`, and `README.md` links together for every release, then update `Unnidentified/homebrew-tap`.

## Releasing

Use `./release.sh --publish` locally on macOS (or run the **Build** workflow on GitHub with `release` ticked), then update `Casks/pathp.rb` in `Unnidentified/homebrew-tap` using `./scripts/render-cask.sh`. See [releasing.md](releasing.md).
