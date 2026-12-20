# Limitations

- **External drive root files:** To avoid macOS replacing external drive sidebar icons with `pathcop`'s app icon (`FB16171915`), the extension registers each external drive's top-level visible folders instead of the drive root itself. The context menu works on and inside every folder, but loose files sitting directly at the root of an external drive (and the empty root background) do not show the menu. Dragging one of those top-level folders into Sidebar Favorites will show `pathcop`'s icon on that folder.
- **Ad-hoc signed (not notarized):** Builds are signed locally with `codesign -s -`. Users must run `xattr -cr /Applications/pathcop.app` once before the first launch.
- **Manual Finder Extension toggle:** Running `pluginkit -e use` registers the extension, but macOS may still require enabling **pathcop** once under **System Settings > General > Login Items & Extensions > Finder Extensions**.
- **macOS 11.0 minimum:** Both split builds target macOS 11.0 because the UI relies on SF Symbols (`NSImage(systemSymbolName:)`). Older versions are unsupported.
- **Hardcoded safety caps:** Copy Tree stops at 5000 entries or depth 8; Copy Contents stops at 200 files, 1 MB total, or 50,000 characters per file. Hidden files are skipped during traversal.
- **Sandbox scope:** The extension is sandboxed with read-only access to user-selected files, `/`, and `/Volumes/`. Special virtual filesystems outside those roots may not show the menu.
- **No auto-updater:** New releases are grabbed from GitHub Releases manually.
- **No bundled tests:** CI checks shell syntax, style rules, split compilation (`arm64` and `x86_64`), and ad-hoc code signatures on `macos-latest`, but cannot click Finder context menus automatically.
