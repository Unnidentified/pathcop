# Limitations

- **External drive root files:** To avoid macOS replacing external drive sidebar icons with `pathp`'s app icon (`FB16171915`), the extension registers each external drive's top-level visible folders instead of the drive root itself. The context menu works on and inside every folder, but loose files sitting directly at the root of an external drive (and the empty root background) do not show the menu. Dragging one of those top-level folders into Sidebar Favorites will show `pathp`'s icon on that folder.
- **Ad-hoc signed (not notarized):** Builds are signed locally with `codesign -s -`. Users may need to run `xattr -cr /Applications/pathp.app` once before the first launch.
- **Manual Finder Extension toggle:** Running `pluginkit -e use` registers the extension, but macOS may still require enabling **pathp** once under **System Settings > General > Login Items & Extensions > Finder Extensions**.
- **macOS 11.0 minimum:** Both split and local builds target macOS 11.0 because the UI relies on SF Symbols (`NSImage(systemSymbolName:)`) and `UniformTypeIdentifiers`. Older versions are unsupported.
- **Static bundle icon in Finder:** While `pathp` is running, `NSApp.applicationIconImage` switches dynamically between Dark and Light icons (`Auto` / `Dark` / `Light`). When `pathp` is not running, Finder displays the bundled `AppIcon.icns` (dark default).
- **Hardcoded Finder safety caps:** Copy Tree stops at 5000 entries or depth 8; Copy Contents stops at 200 files, 1 MB total, or 50,000 characters per file. Hidden files are skipped during traversal.
- **Sandbox scope:** The Finder extension is sandboxed with read-only access to user-selected files, `/`, and `/Volumes/`. Special virtual filesystems outside those roots may not show the menu.
- **`adb` required for `adbpull`:** `adbpull` looks for `adb` on `PATH` and common install folders (`~/Downloads/platform-tools/adb`, `/opt/homebrew/bin/adb`, `/usr/local/bin/adb`, Android SDK). It does not bundle Platform Tools.
- **NTFS filenames are never renamed:** `adbpull` warns on Windows NTFS-unfriendly characters (`<>:"\|?*`) and trailing dots or spaces, and lets you continue or cancel without altering filenames.
- **Read-only on Android:** `adbpull` never deletes or modifies source files on the phone.
- **Test coverage:** Offline unit tests (`Tests/run-tests.swift`) cover `adbpull` parsing, NTFS scanning, pull planning, and NFC manifest diffing, while CI verifies builds and signatures. Finder right-click UI and physical USB phone transfers still require manual verification on macOS.
