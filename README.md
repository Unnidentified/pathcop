# <img src="assets/icon-light.png" width="85" height="85" align="absmiddle" alt="pathp light icon" /> &nbsp;/&nbsp; <img src="assets/icon.png" width="85" height="85" align="absmiddle" alt="pathp dark icon" /> &nbsp;pathp

[![Build](https://github.com/Unnidentified/pathp/actions/workflows/build.yml/badge.svg)](https://github.com/Unnidentified/pathp/actions/workflows/build.yml)
[![CI](https://github.com/Unnidentified/pathp/actions/workflows/ci.yml/badge.svg)](https://github.com/Unnidentified/pathp/actions/workflows/ci.yml)

**pathp** (`paste a path`: copy from a place, paste in another) is a ~7mb minimal native macOS utility combining two very simple tools inside one menu bar app with separate windows:

- **pathcop**: adds four Finder right-click actions (Copy Path, Copy Tree, Copy Contents, Copy Filename) across your startup disk, Desktop, and external drives (`/Volumes/`).
- **adbpull**: pulls folders or files from a connected Android device over `adb` with a finder-style expandable list file explorer, and optional SHA-256 verification (parallel on Android, sequential single-stream on destination).

Both tools open from the menu bar's dropdown (`adbpull`, `pathcop`, `Config`, `Quit both`). Each window includes its own quit button (`Quit pathcop` / `Quit adbpull`) to stop only that module. The app icon switches automatically between Dark and Light mode, and the standalone `Config` window includes the `Auto` / `Dark` / `Light` toggle and `Start on login` option.

Minimum requirements: macOS 11.0+ on Apple Silicon (`arm64`) or Intel (`x86_64`).

### Install with Homebrew

```bash
brew tap Unnidentified/pathp https://github.com/Unnidentified/pathp.git
brew install --cask Unnidentified/pathp/pathp
```

If you previously tapped `Unnidentified/tap`, migrate with:

```bash
brew untap Unnidentified/tap
brew tap Unnidentified/pathp https://github.com/Unnidentified/pathp.git
brew install --cask Unnidentified/pathp/pathp
```

If you use the bundled `adbpull` window and do not have `adb` installed yet:

```bash
brew install --cask android-platform-tools
```
Released under the [MIT License](LICENSE).
