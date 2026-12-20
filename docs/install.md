# Install Guide

## Requirements

- macOS 11.0 Big Sur or newer.
- Apple Silicon (`arm64`) or Intel (`x86_64`).

## Install

1. Download the matching installer from [Releases](https://github.com/Unnidentified/pathcop/releases/latest):
   - Apple Silicon: `pathcop-1.3-arm64.dmg`
   - Intel: `pathcop-1.3-intel.dmg`
2. Open the DMG and drag `pathcop.app` to `/Applications`.
3. Strip the quarantine attribute (the app is ad-hoc signed, not notarized with a paid Apple Developer account):
   ```bash
   xattr -cr /Applications/pathcop.app
   ```
4. Launch `pathcop` once. It creates `~/Library/Application Support/pathcop/prefs.json` and runs `pluginkit -e use -i com.gefaass.pathcop.ext`.
5. Go to **System Settings > General > Login Items & Extensions > Finder Extensions** and toggle **pathcop** on.
6. Relaunch Finder (or run `killall Finder`) if the menu does not appear immediately.

Closing the settings window hides it and drops the Dock icon; `pathcop` stays running in the menu bar and the Finder menu stays active. Clicking **Quit pathcop** (or pressing `Cmd+Q`) disables and stops the Finder extension until you relaunch `pathcop`.

## Build from source

Requires Xcode Command Line Tools (`xcode-select --install`). No full Xcode project is needed.

### Split release bundles (macOS 11.0+)

```bash
./build-split.sh
```

Outputs `pathcop-arm.app` (`arm64`) and `pathcop-intel.app` (`x86_64`), both ad-hoc signed.

### Single local build (arm64, macOS 13.0+)

```bash
./build.sh
```

Outputs `pathcop.app`. Install with:

```bash
cp -R pathcop.app /Applications/ && open /Applications/pathcop.app
killall Finder
```

### GitHub Actions

Fork the repo, open the **Actions** tab, and run the **Build** workflow. Leave `release` unticked to download DMGs as artifacts, or tick `release` to publish a GitHub Release on your fork.

## Uninstall

1. Quit `pathcop` from the menu bar icon (disable **Start on login** first if enabled).
2. Remove `/Applications/pathcop.app`.
3. Optionally delete preferences at `~/Library/Application Support/pathcop/`.
4. Run `killall Finder`.
