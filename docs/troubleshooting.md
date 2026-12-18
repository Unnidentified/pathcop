# Troubleshooting

## macOS says `pathcop` is damaged or cannot be opened

The DMG is ad-hoc signed without Apple notarization. Strip quarantine once:

```bash
xattr -cr /Applications/pathcop.app
```

If macOS still blocks it, remove any old copy from `/Applications`, re-drag from the DMG, run `xattr -cr` again, and open it.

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

Update to `1.3` or newer. Older builds only registered `/` and missed `/Volumes/*`. In `1.3+`, `Resources/ext.entitlements` includes `/Volumes/` and `FinderSync` registers mounted volumes live. If an old version was running, quit `pathcop`, install the new app, and run `killall Finder`.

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
