# <img src="assets/icon.png" width="85" height="85" align="absmiddle" alt="pathcop icon" /> pathcop

[![Build](https://github.com/Unnidentified/pathcop/actions/workflows/build.yml/badge.svg)](https://github.com/Unnidentified/pathcop/actions/workflows/build.yml)
[![CI](https://github.com/Unnidentified/pathcop/actions/workflows/ci.yml/badge.svg)](https://github.com/Unnidentified/pathcop/actions/workflows/ci.yml)

Minimal native macOS utility combining two tools in one menu bar app with separate windows:

- **pathcop**: adds four Finder right-click actions (**Copy Path**, **Copy Tree**, **Copy Contents**, **Copy Filename**) across your startup disk, Desktop, and external drives (`/Volumes/`), with multi-selection support.
- **adbpull**: pulls folders or files from a connected Android device over `adb` with a Finder-style expandable list browser, free-space and NTFS filename checks, and optional SHA-256 verification (parallel on Android, sequential single-stream on destination).

Both tools open from the menu bar icon (`adbpull`, `pathcop`, `Quit both`). Closing either window keeps the app, the other window, and any active Android transfer running.

> Pending renames: both the repository name (`pathcop`) and the `.app` bundle name (`pathcop.app` / `pathcop-arm.app` / `pathcop-intel.app`) are kept as-is for now and are pending a unified rename.

Minimum requirements: macOS 11.0+ on Apple Silicon (`arm64`) or Intel (`x86_64`). `adbpull` requires local `adb` (`android-platform-tools`).

### Install with Homebrew

```bash
brew tap Unnidentified/tap
brew install --cask pathcop
```

If you use the bundled `adbpull` window and do not have `adb` installed yet:

```bash
brew install --cask android-platform-tools
```

### Install from DMG

1. Download [pathcop-2.0-arm64.dmg](https://github.com/Unnidentified/pathcop/releases/download/2.0/pathcop-2.0-arm64.dmg) (Apple Silicon) or [pathcop-2.0-intel.dmg](https://github.com/Unnidentified/pathcop/releases/download/2.0/pathcop-2.0-intel.dmg) (Intel) from [Releases](https://github.com/Unnidentified/pathcop/releases/latest).
2. Drag `pathcop.app` to `/Applications`.
3. Strip quarantine (ad-hoc signed, not Apple notarized):
   ```bash
   xattr -cr /Applications/pathcop.app
   ```
4. Launch `pathcop` once.
5. For Finder context menus, enable **pathcop** under **System Settings > General > Login Items & Extensions > Finder Extensions**, then relaunch Finder (`killall Finder`).

### Docs

| Doc | Contents |
|---|---|
| [docs/install.md](docs/install.md) | Homebrew, DMG install, building from source, and uninstall |
| [docs/architecture.md](docs/architecture.md) | Unified host app, FinderSync extension, `adbpull` engine, and SHA-256 verification |
| [docs/limitations.md](docs/limitations.md) | Known caveats for FinderSync, external volumes, and `adb` transfers |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Fixing Gatekeeper, Finder extension, and Android `adb` issues |
| [docs/releasing.md](docs/releasing.md) | Versioning, DMGs, checksums, and updating the Homebrew tap |
| [docs/handoff.md](docs/handoff.md) | Maintainer runbook, rules, and pending renames |

### License

[MIT](LICENSE)
