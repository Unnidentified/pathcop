# <img src="assets/icon-light.png" width="85" height="85" align="absmiddle" alt="pathp light icon" /> &nbsp;/&nbsp; <img src="assets/icon.png" width="85" height="85" align="absmiddle" alt="pathp dark icon" /> &nbsp;pathp

[![Build](https://github.com/Unnidentified/pathp/actions/workflows/build.yml/badge.svg)](https://github.com/Unnidentified/pathp/actions/workflows/build.yml)
[![CI](https://github.com/Unnidentified/pathp/actions/workflows/ci.yml/badge.svg)](https://github.com/Unnidentified/pathp/actions/workflows/ci.yml)

**pathp** ("path, paste": copy from a place, paste in another) is a minimal native macOS utility combining two tools inside one menu bar app with separate windows:

- **pathcop**: adds four Finder right-click actions (**Copy Path**, **Copy Tree**, **Copy Contents**, **Copy Filename**) across your startup disk, Desktop, and external drives (`/Volumes/`), with multi-selection support.
- **adbpull**: pulls folders or files from a connected Android device over `adb` with a Finder-style expandable list browser, free-space and NTFS filename checks, and optional SHA-256 verification (parallel on Android, sequential single-stream on destination).

Both tools open from the menu bar icon (`adbpull`, `pathcop`, `Theme`, `Quit both`). Closing either window keeps the app, the other window, and any active Android transfer running, and each window includes its own quit button (`Quit pathcop` / `Quit adbpull`) to stop only that module. The bundled Bauhaus app icon switches automatically between Dark and Light mode (with an `Auto` / `Dark` / `Light` toggle in the standalone `Theme` window).

Minimum requirements: macOS 11.0+ on Apple Silicon (`arm64`) or Intel (`x86_64`). `adbpull` requires local `adb` (`android-platform-tools`).

### Install with Homebrew

```bash
brew tap Unnidentified/tap
brew install --cask pathp
```

If you use the bundled `adbpull` window and do not have `adb` installed yet:

```bash
brew install --cask android-platform-tools
```

### Install from DMG

1. Download [pathp-2.1-arm64.dmg](https://github.com/Unnidentified/pathp/releases/download/2.1/pathp-2.1-arm64.dmg) (Apple Silicon) or [pathp-2.1-intel.dmg](https://github.com/Unnidentified/pathp/releases/download/2.1/pathp-2.1-intel.dmg) (Intel) from [Releases](https://github.com/Unnidentified/pathp/releases/latest).
2. Drag `pathp.app` to `/Applications`.
3. Strip quarantine (ad-hoc signed, not Apple notarized):
   ```bash
   xattr -cr /Applications/pathp.app
   ```
4. Launch `pathp` once.
5. For Finder context menus, enable **pathp** under **System Settings > General > Login Items & Extensions > Finder Extensions**, then relaunch Finder (`killall Finder`).

### Docs

| Doc | Contents |
|---|---|
| [docs/install.md](docs/install.md) | Homebrew, DMG install, building from source, and uninstall |
| [docs/architecture.md](docs/architecture.md) | Unified host app, FinderSync extension, `adbpull` engine, adaptive app icon, and SHA-256 verification |
| [docs/icons.md](docs/icons.md) | Bauhaus dark and light icon design, palette, full exploration archive, and generator scripts |
| [docs/limitations.md](docs/limitations.md) | Known caveats for FinderSync, external volumes, and `adb` transfers |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Fixing Gatekeeper, Finder extension, and Android `adb` issues |
| [docs/releasing.md](docs/releasing.md) | Versioning, DMGs, checksums, and updating the Homebrew tap |
| [docs/changelog.md](docs/changelog.md) | Release history (newest first) |
| [docs/handoff.md](docs/handoff.md) | Maintainer runbook and hard constraints |

### License

[MIT](LICENSE)
