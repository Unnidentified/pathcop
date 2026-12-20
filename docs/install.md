# Install Guide

## Requirements

- macOS 11.0 Big Sur or newer.
- Apple Silicon (`arm64`) or Intel (`x86_64`).
- For the bundled `adbpull` window: local `adb` (`android-platform-tools`) and an Android device with USB debugging enabled.

## Install with Homebrew

The Homebrew casks live directly in this repository (`Casks/pathp.rb` and `Casks/adbpull.rb`).

```bash
brew tap Unnidentified/pathp https://github.com/Unnidentified/pathp.git
brew install --cask Unnidentified/pathp/pathp
```

### Migrating from `Unnidentified/tap`

The separate `Unnidentified/homebrew-tap` repository has been retired. If you tapped it previously:

```bash
brew untap Unnidentified/tap
brew tap Unnidentified/pathp https://github.com/Unnidentified/pathp.git
brew install --cask Unnidentified/pathp/pathp
```

Install `adb` if you plan to use `adbpull` and do not already have Android Platform Tools:

```bash
brew install --cask android-platform-tools
```

Then strip quarantine if macOS blocks the first launch (ad-hoc signed, not notarized):

```bash
xattr -cr /Applications/pathp.app
```

Open `pathp`, then enable the Finder right-click menu under **System Settings > General > Login Items & Extensions > Finder Extensions > pathp**.

If you only want standalone `adbpull` without the Finder extension, it is also available from this same repository tap:

```bash
brew install --cask Unnidentified/pathp/adbpull
```

## Install from DMG

1. Download the matching installer from [Releases](https://github.com/Unnidentified/pathp/releases/latest):
   - Apple Silicon: `pathp-2.2-arm64.dmg`
   - Intel: `pathp-2.2-intel.dmg`
   - Checksums: `sha256sums.txt`
2. Open the DMG and drag `pathp.app` to `/Applications`.
3. Strip the quarantine attribute (the app is ad-hoc signed, not notarized with a paid Apple Developer account):
   ```bash
   xattr -cr /Applications/pathp.app
   ```
4. Launch `pathp` once. It migrates any existing `pathcop` preferences into `~/Library/Application Support/pathp/prefs.json` and runs `pluginkit -e use -i com.gefaass.pathp.ext`.
5. Go to **System Settings > General > Login Items & Extensions > Finder Extensions** and toggle **pathp** on.
6. Relaunch Finder (or run `killall Finder`) if the menu does not appear immediately.

Use the menu bar icon (`adbpull`, `pathcop`, `Config`, `Quit both`) to open any window. Closing a window hides only that window and leaves the other tools and any active Android transfer running. Use **Quit pathcop** or **Quit adbpull** inside a window to stop only that module, or click **Quit both** (or press `Cmd+Q`) in the menu bar to terminate the entire app.

## Build from source

Requires Xcode Command Line Tools (`xcode-select --install`). No full Xcode project is needed.

### Split release bundles (macOS 11.0+)

```bash
./build-split.sh
```

Outputs `pathp-arm.app` (`arm64`) and `pathp-intel.app` (`x86_64`), both ad-hoc signed.

### Single local build (host arch, macOS 11.0+)

```bash
./build.sh
```

Outputs `pathp.app`. Install with:

```bash
cp -R pathp.app /Applications/ && open /Applications/pathp.app
killall Finder
```

### GitHub Actions

Fork the repo, open the **Actions** tab, and run the **Build** workflow. Leave `release` unticked to download DMGs and `sha256sums.txt` as artifacts, or tick `release` to publish a GitHub Release on your fork.

## Uninstall

1. Click **Quit both** from the menu bar icon (disable **Start on login** in the `Config` window first if enabled).
2. Remove `/Applications/pathp.app` (or run `brew uninstall --cask pathp`).
3. Optionally delete preferences at `~/Library/Application Support/pathp/` and `~/Library/Preferences/com.gefaass.pathp.plist`.
4. Run `killall Finder`.
