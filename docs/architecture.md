# Architecture

`pathcop` is a native macOS app with an embedded Finder Sync extension, compiled directly with `swiftc` and `clang` without an Xcode project.

## Components

| Path | Identifier | Role |
|---|---|---|
| `Sources/App/main.swift` | `com.gefaass.pathcop` | Host app: menu bar icon, settings window, login item, enables extension via `pluginkit` |
| `Sources/Ext/FinderSync.swift` | `com.gefaass.pathcop.ext` | Sandboxed `FIFinderSync` extension implementing the 4 context menu actions |
| `Sources/Ext/main.m` | `pathext` | Calls `NSExtensionMain(argc, argv)` |
| `Resources/ext.entitlements` | Sandbox | App Sandbox + read-only user-selected files + `/` and `/Volumes/` exceptions |
| `Resources/AppIcon.icns` | Icon | Bundled macOS app icon |
| `build.sh` | Build | Single `arm64-apple-macos13.0` local build (`pathcop.app`) |
| `build-split.sh` | Build | Split `arm64` and `x86_64` builds targeting `macOS 11.0+` |
| `release.sh` | Release | Version checks, split builds, DMG packaging, signature checks, optional publish |

## Settings sharing

Ad-hoc builds cannot use Apple App Groups, so the host app and extension share a JSON file at:

```text
~/Library/Application Support/pathcop/prefs.json
```

If that file is missing and an old `~/Library/Application Support/CopyPath/prefs.json` exists, both the host app and extension migrate/fall back to it. The extension reads the JSON fresh on every right-click, so toggling menu items takes effect immediately without IPC or relaunch.

Supported keys (all default to `true`):

- `copyPath`
- `copyTree`
- `copyContents`
- `copyFilename`
- `filenameKeepExtension`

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

Putting a volume root directly into `directoryURLs` causes macOS Finder to replace that drive's sidebar icon with `pathcop`'s app icon (`FB16171915`, confirmed on macOS 27.3 where both `template_*` sidebar chunks in `AppIcon.icns` and extension-level icon keys are ignored).

To keep external drive icons native, `FinderSync` registers `/` synchronously and then scans every non-root mounted volume (skipping `/System/Volumes/*`) on a dedicated background `DispatchQueue` (`com.gefaass.pathcop.volume-scan`). For each volume, it registers its top-level non-hidden, non-symlink subdirectories instead of the volume root itself. It subscribes to:

- `NSWorkspace.didMountNotification`
- `NSWorkspace.didUnmountNotification`
- `NSWorkspace.didRenameVolumeNotification`

It also triggers an async throttled refresh (`refreshDirectoryURLsIfStale`, 5-second cooldown) from `menu(for:)` so newly created top-level folders or missed mount events are picked up without blocking the right-click menu.

## Host app bootstrap and login items

`Sources/App/main.swift` wires `NSApplication.shared.delegate` directly instead of using `@main` (without a Main nib, `@main` never invokes `applicationDidFinishLaunching`).

Login items are gated behind `#available(macOS 13.0, *)`:

- macOS 13+: `SMAppService.mainApp.register()` / `unregister()` / `status`.
- macOS 11 and 12: `LSSharedFileList` session login items.

Closing the window hides it and sets activation policy to `.accessory` (removes the Dock icon while keeping the menu bar item and extension alive). Explicitly quitting runs `pluginkit -e ignore -i com.gefaass.pathcop.ext` and stops `pathext`, except during logout/reboot (`NSWorkspace.willPowerOffNotification`). Relaunching runs `pluginkit -e use -i com.gefaass.pathcop.ext`.
