# Handoff

Current-state maintainer runbook. Read this before working on the repo.

## What this is

Tiny native macOS Finder Sync utility (`com.gefaass.pathcop` + `com.gefaass.pathcop.ext`) that adds **Copy Path**, **Copy Tree**, **Copy Contents** and **Copy Filename** to Finder's context menu. Built with `swiftc` and `clang` directly, no Xcode project.

## Current state

- Version `1.3` (`CFBundleVersion` `4`), macOS `11.0+` on both `arm64` and `x86_64`.
- Supports startup disk, Desktop, multi-select, and live external volumes (`/Volumes/`).
- Full technical detail lives in [architecture.md](architecture.md). Other docs: [install.md](install.md), [limitations.md](limitations.md), [troubleshooting.md](troubleshooting.md), [releasing.md](releasing.md).

## Rules

- Follow [CONTRIBUTING.md](../CONTRIBUTING.md). Short conventional commits, squash merge, no em dashes, en dashes, or emoji anywhere.
- Keep `macOS 11.0` compatibility in `build-split.sh` and both `Info.plist` files. Gate newer APIs with `#available`.
- Keep right-click menu handling fast and non-blocking (no per-volume `stat()` or symlink resolution).
- Keep the safety caps in `FinderSync.swift`.
- Bump `CFBundleShortVersionString`, `CFBundleVersion`, `release.sh`, and `README.md` links together for every release.

## Releasing

Use `./release.sh --publish` locally on macOS, or run the **Build** workflow on GitHub with `release` ticked. See [releasing.md](releasing.md).
