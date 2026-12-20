# Architecture

`pathp` ("path, paste": copy from a place, place in another) is a unified native macOS app (`com.gefaass.pathp`) with an embedded Finder Sync extension (`com.gefaass.pathp.ext`) and the bundled `adbpull` Android transfer window, compiled directly with `swiftc` and `clang` without an Xcode project or third-party dependencies.

## Components

| Path | Identifier | Role |
|---|---|---|
| `Sources/App/main.swift` | `com.gefaass.pathp` | Host app: menu bar icon (`adbpull`, `pathcop`, `Quit both`), pathcop settings window, adaptive dark/light app icon switching, login item, extension lifecycle, safe quit handling |
| `Sources/App/AdbPull/AdbPullWindowController.swift` | `com.gefaass.pathp` | Independent `adbpull` transfer window and Finder-style expandable `NSOutlineView` remote Android browser sheet |
| `Sources/App/AdbPull/AdbClient.swift` | `com.gefaass.pathp` | Automatic `adb` lookup, cancellable process runner, device detection, remote listing and inventory queries |
| `Sources/App/AdbPull/TransferEngine.swift` | `com.gefaass.pathp` | Preflight checks (existence, exact bytes, free space, NTFS scan), non-nesting folder and single-file `adb pull`, live progress poller |
| `Sources/App/AdbPull/Verifier.swift` | `com.gefaass.pathp` | Parallel Android `sha256sum`, sequential single-stream local `CC_SHA256`, single-file and folder verification with NFC path comparison |
| `Sources/App/AdbPull/CoreLogic.swift` | `com.gefaass.pathp` | Pure functions for device parsing, remote entry parsing, NTFS scanning, pull planning, manifest diffing, and formatting |
| `Sources/Ext/FinderSync.swift` | `com.gefaass.pathp.ext` | Sandboxed `FIFinderSync` extension implementing the 4 context menu actions |
| `Sources/Ext/main.m` | `pathext` | Calls `NSExtensionMain(argc, argv)` |
| `Resources/AppIcon*.icns` | Icons | Dark default (`AppIcon.icns`, `AppIconDark.icns`) and Light (`AppIconLight.icns`) Bauhaus icons |
| `Resources/ext.entitlements` | Sandbox | App Sandbox + read-only user-selected files + `/` and `/Volumes/` exceptions |
| `Tests/run-tests.swift` | Tests | Standalone offline Swift unit tests for `CoreLogic.swift` |
| `scripts/render-cask.sh` | Packaging | Renders `Casks/pathp.rb` for `Unnidentified/homebrew-tap` from `SHA256SUMS.txt` |
| `build.sh` | Build | Single host-arch local build targeting `macOS 11.0+` (`pathp.app`) |
| `build-split.sh` | Build | Split `arm64` and `x86_64` builds targeting `macOS 11.0+` |
| `release.sh` | Release | Version checks, style check, unit tests, split builds, DMG packaging, `SHA256SUMS.txt`, optional publish |

## Process and window lifecycle

One host app process manages the menu bar item (`doc.on.doc` SF Symbol) and two independent windows (`pathcop` and `adbpull`), both configured with `isReleasedWhenClosed = false`:

- Opening `adbpull` or `pathcop` from the menu bar switches activation policy to `.regular` and focuses only that window without disturbing the other.
- Closing either window hides only that window. An active `adb` transfer continues running in the background if the `adbpull` window is closed, and reopening `adbpull` restores live progress.
- When both windows are hidden, activation policy drops to `.accessory` (removes the Dock icon while keeping the menu bar item and extension alive).
- Selecting **Quit both** (or `Cmd+Q`) checks `adbpullController.isTransferRunning`; if a transfer is active, a confirmation dialog warns before cancelling subprocesses cleanly. On explicit quit (outside logout/reboot), the app runs `pluginkit -e ignore -i com.gefaass.pathp.ext` and stops `pathext`.

All `adb` subprocess execution lives strictly inside the unprivileged host app (`Sources/App/AdbPull/`). The sandboxed FinderSync extension (`Sources/Ext/`) never invokes `adb`.

## Adaptive app icon

`pathp.app` ships `AppIcon.icns` (dark default), `AppIconDark.icns`, and `AppIconLight.icns` in `Contents/Resources/` (see [icons.md](icons.md) for the full design study and archive).

- The `App icon` control in settings persists `appIconMode` (`auto`, `dark`, `light`) in `UserDefaults`, defaulting to `auto`.
- In `auto` mode, `AppDelegate` observes both `AppleInterfaceThemeChangedNotification` via `DistributedNotificationCenter` and `NSApp.effectiveAppearance` via KVO, updating `NSApp.applicationIconImage` immediately when macOS switches between Light and Dark mode.

## Settings sharing and migration

Ad-hoc builds cannot use Apple App Groups, so the host app and Finder extension share a JSON file at:

```text
~/Library/Application Support/pathp/prefs.json
```

If that file is missing, both the host app and extension migrate/fall back from `~/Library/Application Support/pathcop/prefs.json` and then `~/Library/Application Support/CopyPath/prefs.json`. The extension reads the JSON fresh on every right-click, so toggling menu items takes effect immediately without IPC or relaunch.

Supported keys (all default to `true`):

- `copyPath`
- `copyTree`
- `copyContents`
- `copyFilename`
- `filenameKeepExtension`

`adbpull` stores its UI preferences in `UserDefaults` under namespaced `adbpull.*` keys (`originPath`, `destinationPath`, `preserveTimestamps`, `skipNomedia`, `verifySha256`), migrating once from the legacy `com.gefaass.pathcop` domain on first launch if needed.

## Context menu actions

The menu appears in `.contextualMenuForItems`, `.contextualMenuForContainer` and `.contextualMenuForSidebar`. Selected items take priority over `targetedURL()` (empty folder background / Desktop).

Menu icons are rendered from SF Symbols centered on a shared 16x16 white canvas with `isTemplate = false`, so wide symbols like `textformat` align cleanly with the rest and stay readable across highlight states.

### Copy Path

Joins target paths with spaces for multi-selection. Paths containing spaces, double quotes, or single quotes are wrapped in double quotes (with internal `"` escaped) so they paste cleanly into a shell.

### Copy Filename

Copies `lastPathComponent`, or strips the extension via `deletingPathExtension()` when `filenameKeepExtension` is `false` (leaving dotfiles intact when `stem` is empty). Multi-select joins with spaces.

### Copy Contents

Adaptive output:

- Single non-directory file: copies raw file text.
- Folder or multiple items: builds a markdown-fenced tree grouped under the longest common base directory. Language tags are inferred by filename (`Dockerfile`, `Makefile`) or extension.

Binary filtering skips common binary extensions first, then reads up to 8192 bytes and rejects files containing a NUL byte (`0`). Text decoding tries UTF-8, then UTF-16, then Mac OS Roman.

### Copy Tree

Renders an ASCII/box-drawing tree for directories (directories first, then files, case-insensitive alphabetical) with modification and creation timestamps (`d MMM yyyy HH:mm`). Single files copy as filename plus date suffix. Hidden files are skipped.

## Safety caps

| Limit | Value | Where |
|---|---|---|
| Max tree entries | `5000` | `FinderSync.swift` (`maxTreeEntries`) |
| Max tree depth | `8` | `FinderSync.swift` (`maxTreeDepth`) |
| Max content files | `200` | `FinderSync.swift` (`maxContentFiles`) |
| Max total content bytes | `1_000_000` | `FinderSync.swift` (`maxContentBytes`) |
| Max chars per file in tree | `50_000` | `FinderSync.swift` (`clip`) |

## External volumes and live updates

Finder only invokes a `FIFinderSync` extension for paths under its registered `directoryURLs`. Registering `/` only covers the startup disk; external drives mounted under `/Volumes/` are separate filesystem roots.

Putting a volume root directly into `directoryURLs` causes macOS Finder to replace that drive's sidebar icon with the app icon (`FB16171915`, confirmed on macOS 27.3 where both `template_*` sidebar chunks in `AppIcon.icns` and extension-level icon keys are ignored).

To keep external drive icons native, `FinderSync` registers `/` synchronously and then scans every non-root mounted volume (skipping `/System/Volumes/*`) on a dedicated background `DispatchQueue` (`com.gefaass.pathp.volume-scan`). For each volume, it registers its top-level non-hidden, non-symlink subdirectories instead of the volume root itself. It subscribes to:

- `NSWorkspace.didMountNotification`
- `NSWorkspace.didUnmountNotification`
- `NSWorkspace.didRenameVolumeNotification`

It also triggers an async throttled refresh (`refreshDirectoryURLsIfStale`, 5-second cooldown) from `menu(for:)` so newly created top-level folders or missed mount events are picked up without blocking the right-click menu.

## Android transfer engine (`adbpull`)

### Non-nesting pull planning

Running `adb pull /src/Folder /dest/Folder` when `/dest/Folder` already exists can nest files into `/dest/Folder/Folder`. `TransferEngine` avoids this by planning pulls against the origin folder's children:

- Every planned item is pulled into its parent directory inside the destination (`dest/` or `dest/<subdir>/`), so `Origin/DataBackup` always lands at `Destination/DataBackup`.
- When **Skip `.nomedia`** is enabled, directories with no `.nomedia` descendants stay whole-directory `adb pull` calls to preserve full USB 3 streaming throughput. Only directories containing a `.nomedia` file are split into clean child entries so `.nomedia` is never written to the destination.
- Selecting a single file pulls it directly into `Destination/` and verifies only that file.

### Preflight checks

Before copying starts, `TransferEngine.preflight` runs:

1. Remote path type check (`directory` or regular `file`) and exact byte inventory (`find . -type f -exec stat -c '%s %n' {} +`).
2. Destination free space check via `URLResourceKey.volumeAvailableCapacityForImportantUsageKey` / `statfs`. Transfers abort cleanly before writing if free space is insufficient.
3. NTFS filename scan across all relative paths, flagging `<>:"\|?*` plus trailing dots or spaces. If any are found, an alert lists examples and asks to Continue or Cancel without renaming anything.

### SHA-256 verification

When **Verify SHA-256 after transfer** is checked, `Verifier` runs both sides concurrently on background queues:

- **Android side**: `find . -type f [! -name '.nomedia'] -print0 | xargs -0 -n 1 -P 4 sha256sum | sort -k2` (or single-file `sha256sum`) uses parallel flash reads.
- **Destination side**: single-threaded `CC_SHA256` with an 8 MB buffer reading sorted paths, keeping reads sequential so external spinning HDDs do not thrash.
- Relative paths on both sides are normalized to Unicode NFC before diffing to avoid false mismatches between Android NFC and macOS NFD filenames. `.DS_Store` files on the destination are ignored.

## Host app bootstrap and login items

`Sources/App/main.swift` wires `NSApplication.shared.delegate` directly instead of using `@main` (without a Main nib, `@main` never invokes `applicationDidFinishLaunching`). A minimal `App` and `Edit` main menu is installed so `Cmd+Q` and `Cmd+C/V/X/A` work in both windows.

Login items are gated behind `#available(macOS 13.0, *)`:

- macOS 13+: `SMAppService.mainApp.register()` / `unregister()` / `status`.
- macOS 11 and 12: `LSSharedFileList` session login items.
