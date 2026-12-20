# Releasing

## Versioning

The version string must match in three checked places (plus `Casks/pathp.rb` hashes updated after packaging):

1. `VERSION` in `release.sh`
2. `CFBundleShortVersionString` (and bump `CFBundleVersion`) in `Sources/App/Info.plist`
3. `CFBundleShortVersionString` (and bump `CFBundleVersion`) in `Sources/Ext/Info.plist`
4. `version` in `Casks/pathp.rb` (and update SHA-256 hashes after packaging)

Also add a `## <version>` section at the top of [docs/changelog.md](changelog.md) with short plain release notes.

## Branch and PR conventions

- Branch from `main` using `type/short-description` (for example `fix/volume-refresh`).
- Use short conventional titles: `type: description`, lowercase, no scope, no trailing period, no `(#N)` suffix.
- Keep titles roughly 45 characters or fewer so GitHub does not clip the PR number when squash merged (`subject (#N)`).
- Keep PR descriptions short and plain with no section headers. Note what changed and what macOS version/arch you tested on.
- Squash merge only, with head branches auto-deleted.
- No em dashes, en dashes, or emoji anywhere in commits, docs, comments, or UI strings (`scripts/check-style.py` enforces this in CI).

## Checks before releasing

```bash
bash -n build.sh build-split.sh release.sh scripts/render-cask.sh
python3 scripts/check-style.py
SDK=$(xcrun --show-sdk-path)
mkdir -p build
swiftc -sdk "$SDK" -o build/run-tests Sources/App/Modules/AdbPull/CoreLogic.swift Tests/run-tests.swift
./build/run-tests
./build.sh
./build-split.sh
codesign -v --deep --strict pathp.app pathp-arm.app pathp-intel.app
```

## Publishing

### Option 1: Local (`release.sh`)

```bash
./release.sh            # check, test, build DMGs + sha256sums.txt, preview Homebrew cask
./release.sh --publish  # also tag, push, and create the GitHub Release
```

### Option 2: Build workflow

1. Merge the version bump to `main` first.
2. Open **Actions > Build** on GitHub.
3. Tick `release` and run the workflow on `main`.
4. It runs checks and tests, builds both DMGs and `sha256sums.txt` on `macos-latest`, uploads artifacts, and publishes the GitHub Release using the matching section in `docs/changelog.md` via `scripts/extract-changelog.py`.

## Updating the embedded Homebrew cask

`release.sh` updates `Casks/pathp.rb` in this repository directly from `sha256sums.txt`:

```bash
./scripts/render-cask.sh --write
brew style Casks/pathp.rb
```

Commit and push `Casks/pathp.rb` on a branch/PR after publishing the GitHub Release, then verify against the live release:

```bash
brew tap Unnidentified/pathp https://github.com/Unnidentified/pathp.git
brew update
brew audit --cask Unnidentified/pathp/pathp
```
