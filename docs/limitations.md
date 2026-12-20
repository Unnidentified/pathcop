# Limitations

- **Pending rename:** Both the repository name (`pathcop`) and `.app` bundle name (`pathcop.app`) are kept as-is for the unified `pathcop` + `adbpull` release until a dedicated rename pass.
- **External drive root files:** To avoid macOS replacing external drive sidebar icons with `pathcop`'s app icon (`FB16171915`), the extension registers each external drive's top-level visible folders instead of the drive root itself. The context menu works on and inside every folder, but loose files sitting directly at the root of an external drive (and the empty root background) do not show the menu. Dragging one of those top-level folders into Sidebar Favorites will show `pathcop`'s icon on that folder.
- **Ad-hoc signed (not notarized):** Builds are signed locally with `codesign -s -`. Users may need to run `xattr -cr /Applications/pathcop.app` once before the first launch.
- **Manual Finder Extension toggle:** Running `pluginkit -e use` registers the extension, but macOS may still require enabling **pathcop** once under **System Settings > General > Login Items & Extensions > Finder Extensions**.
- **macOS 11.0 minimum:** Both split and local builds target macOS 11.0 because the UI relies on SF Symbols (`NSImage(systemSymbolName:)`) and `UniformTypeIdentifiers`. Older versions are unsupported.
- **Hardcoded Finder safety caps:** Copy Tree stops at 5000 entries or depth 8; Copy Contents stops at 200 files, 1 MB total, or 50,000 characters per file. Hidden files are skipped during traversal.
- **Sandbox scope:** The Finder extension is sandboxed with read-only access to user-selected files, `/`, and `/Volumes/`. Special virtual filesystems outside those roots may not show the menu.
- **`adb` required for `adbpull`:** `adbpull` looks for `adb` on `PATH` and common install folders (`~/Downloads/platform-tools/adb`, `/opt/homebrew/bin/adb`, `/usr/local/bin/adb`, Android SDK). It does not bundle Platform Tools.
- **NTFS filenames are never renamed:** `adbpull` warns on Windows NTFS-unfriendly characters (`<>:"\|?*`) and trailing dots or spaces, and lets you continue or cancel without altering filenames.
- **Read-only on Android:** `adbpull` never deletes or modifies source files on the phone.
- **Test coverage:** Offline unit tests (`Tests/run-tests.swift`) cover `adbpull` parsing, NTFS scanning, pull planning, and NFC manifest diffing, while CI verifies builds and signatures. Finder right-click UI and physical USB phone transfers still require manual verification on macOS.
