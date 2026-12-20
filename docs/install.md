# Install Guide

## Requirements

- macOS 11.0 Big Sur or newer.
- Apple Silicon (`arm64`) or Intel (`x86_64`).
- For the bundled `adbpull` window: local `adb` (`android-platform-tools`) and an Android device with USB debugging enabled.

## Install with Homebrew

```bash
brew tap Unnidentified/tap
brew install --cask pathcop
```

Install `adb` if you plan to use `adbpull` and do not already have Android Platform Tools:

```bash
brew install --cask android-platform-tools
```

Then strip quarantine if macOS blocks the first launch (ad-hoc signed, not notarized):

```bash
xattr -cr /Applications/pathcop.app
```

Open `pathcop`, then enable the Finder right-click menu under **System Settings > General > Login Items & Extensions > Finder Extensions > pathcop**.

If you only want standalone `adbpull` without the Finder extension, it is also available from the same tap:

```bash
brew install --cask adbpull
```

## Install from DMG

1. Download the matching installer from [Releases](https://github.com/Unnidentified/pathcop/releases/latest):
   - Apple Silicon: `pathcop-2.0-arm64.dmg`
   - Intel: `pathcop-2.0-intel.dmg`
   - Checksums: `SHA256SUMS.txt`
2. Open the DMG and drag `pathcop.app` to `/Applications`.
3. Strip the quarantine attribute (the app is ad-hoc signed, not notarized with a paid Apple Developer account):
   ```bash
   xattr -cr /Applications/pathcop.app
   ```
4. Launch `pathcop` once. It creates `~/Library/Application Support/pathcop/prefs.json` and runs `pluginkit -e use -i com.gefaass.pathcop.ext`.
5. Go to **System Settings > General > Login Items & Extensions > Finder Extensions** and toggle **pathcop** on.
6. Relaunch Finder (or run `killall Finder`) if the menu does not appear immediately.

Use the menu bar icon (`adbpull`, `pathcop`, `Quit both`) to open either window. Closing either window hides only that window and leaves the other tool and any active Android transfer running. Clicking **Quit both** (or pressing `Cmd+Q`) warns if a transfer is active and disables/stops the Finder extension until relaunch.

## Build from source

Requires Xcode Command Line Tools (`xcode-select --install`). No full Xcode project is needed.

### Split release bundles (macOS 11.0+)

```bash
./build-split.sh
```

Outputs `pathcop-arm.app` (`arm64`) and `pathcop-intel.app` (`x86_64`), both ad-hoc signed.

### Single local build (host arch, macOS 11.0+)

```bash
./build.sh
```

Outputs `pathcop.app`. Install with:

```bash
cp -R pathcop.app /Applications/ && open /Applications/pathcop.app
killall Finder
```

### GitHub Actions

Fork the repo, open the **Actions** tab, and run the **Build** workflow. Leave `release` unticked to download DMGs and `SHA256SUMS.txt` as artifacts, or tick `release` to publish a GitHub Release on your fork.

## Uninstall

1. Click **Quit both** from the menu bar icon (disable **Start on login** in the `pathcop` window first if enabled).
2. Remove `/Applications/pathcop.app` (or run `brew uninstall --cask pathcop`).
3. Optionally delete preferences at `~/Library/Application Support/pathcop/` and `~/Library/Preferences/com.gefaass.pathcop.plist`.
4. Run `killall Finder`.
