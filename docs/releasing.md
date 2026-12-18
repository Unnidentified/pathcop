# Releasing

## Versioning

The version string must match in four places before releasing (`release.sh` checks them and refuses to build on a mismatch):

1. `VERSION` in `release.sh`
2. `CFBundleShortVersionString` (and bump `CFBundleVersion`) in `Sources/App/Info.plist`
3. `CFBundleShortVersionString` (and bump `CFBundleVersion`) in `Sources/Ext/Info.plist`
4. Direct download links in `README.md` (`releases/download/<version>/...`)

Also add `CHANGELOG-<version>.md` at the repo root with short plain release notes.

## Branch and PR conventions

- Branch from `main` using `type/short-description` (for example `fix/volume-refresh`).
- Use short conventional titles: `type: description`, lowercase, no scope, no trailing period, no `(#N)` suffix.
- Keep titles roughly 45 characters or fewer so GitHub does not clip the PR number when squash merged (`subject (#N)`).
- Keep PR descriptions short and plain with no section headers. Note what changed and what macOS version/arch you tested on.
- Squash merge only, with head branches auto-deleted.
- No em dashes, en dashes, or emoji anywhere in commits, docs, comments, or UI strings (`scripts/check-style.py` enforces this in CI).

## Checks before releasing

```bash
bash -n build.sh build-split.sh release.sh
python3 scripts/check-style.py
./build-split.sh
codesign -v --deep --strict pathcop-arm.app
codesign -v --deep --strict pathcop-intel.app
```

## Publishing

### Option 1: Local (`release.sh`)

```bash
./release.sh            # build and package DMGs only, verify signatures & lipo
./release.sh --publish  # also commit, tag, push, and create the GitHub Release
```

### Option 2: Build workflow

1. Tag or bump the version on `main` first.
2. Open **Actions > Build** on GitHub.
3. Tick `release` and run the workflow on `main`.
4. It builds both DMGs on `macos-latest`, uploads artifacts, and publishes the GitHub Release using `CHANGELOG-<version>.md` if present.
