# Troubleshooting

## macOS says `pathcop` is damaged or cannot be opened

The DMG is ad-hoc signed without Apple notarization. Strip quarantine once:

```bash
xattr -cr /Applications/pathcop.app
```

If macOS still blocks it, remove any old copy from `/Applications`, re-drag from the DMG (or reinstall via Homebrew), run `xattr -cr` again, and open it.

## Right-click menu does not show up

1. Open **System Settings > General > Login Items & Extensions > Finder Extensions** and confirm **pathcop** is toggled on.
2. Check extension registration from Terminal:
   ```bash
   pluginkit -m -v -i com.gefaass.pathcop.ext
   ```
   To force-enable it:
   ```bash
   pluginkit -e use -i com.gefaass.pathcop.ext
   ```
3. Restart Finder:
   ```bash
   killall Finder
   ```
4. Make sure only one copy of `pathcop.app` exists on disk (remove build outputs or duplicates from `Downloads`).

## Menu does not appear on external drives or network shares

Update to `1.3` or newer (`2.0` includes this). `Resources/ext.entitlements` includes `/Volumes/` and `FinderSync` registers mounted volumes live. Note that loose files at the root of an external drive do not show the menu because top-level subdirectories are registered instead of the drive root (see [limitations.md](limitations.md)).

## Settings changes do not apply

Check that `~/Library/Application Support/pathcop/prefs.json` exists and is readable:

```bash
cat ~/Library/Application Support/pathcop/prefs.json
```

The extension reads `prefs.json` on every right-click, so toggling a checkbox applies immediately without restarting `pathcop` or Finder.

## `Start on login` checkbox unchecks itself

On macOS 13+, `SMAppService.mainApp.register()` can fail if the app is launched from a DMG or translocated path instead of `/Applications/pathcop.app`. Drag it to `/Applications`, run `xattr -cr`, relaunch, and toggle again.

## Copy Contents prints `(no readable text files found)`

All selected items were skipped by the binary extension filter, had a NUL byte in the first 8192 bytes, were hidden files inside a directory, or could not be read due to permissions.

## `adbpull` says `adb not found`

Install Android Platform Tools via Homebrew:

```bash
brew install --cask android-platform-tools
```

Or extract Google's Platform Tools zip into `~/Downloads/platform-tools/` so `~/Downloads/platform-tools/adb` exists, then click **Refresh** in the `adbpull` window.

## `adbpull` says device is `unauthorized` or `offline`

1. Unlock the Android phone and accept the **Allow USB debugging** prompt.
2. Make sure USB mode is active and the cable supports data (try replugging if it shows `offline`).
3. Click **Refresh** in the `adbpull` window.

## `adbpull` warns about NTFS-unfriendly filenames

Paths containing `<>:"\|?*` or ending with a dot or space (for example `mp3.`) are flagged before copying because Windows NTFS rejects them. `adbpull` never silently renames files; click **Continue** if your destination filesystem accepts them (APFS, ext4, or Tuxera NTFS on macOS), or **Cancel** to rename them on the phone first.

## SHA-256 verification reports missing, extra, or mismatched files

- **Mismatched**: a file was modified or corrupted during transfer. Re-run the transfer into an empty destination folder.
- **Extra**: unrelated files were already inside the destination folder before pulling a directory. Pull into an empty folder for a clean verification manifest.
- **Missing**: check whether the destination drive disconnected or ran out of space mid-transfer.
