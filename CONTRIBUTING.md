# Contributing to pathcop

Thank you for helping improve pathcop. Please read [docs/handoff.md](docs/handoff.md) before changing code.

## Requirements

- macOS 11.0 or newer (Apple Silicon or Intel).
- Xcode Command Line Tools (`xcode-select --install`). No full Xcode project is needed.
- Python 3 for the style check.

## Building and Checking Locally

```bash
bash -n build.sh build-split.sh release.sh
python3 scripts/check-style.py
./build-split.sh
```

`./build-split.sh` produces `pathcop-arm.app` and `pathcop-intel.app`, both ad-hoc signed with `macOS 11.0` minimum deployment target.

## Pull Requests and Commit Style

- Branch from `main` using `type/short-description` where `type` is one of `feat`, `fix`, `docs`, `chore`, `ci`, `refactor`.
- Keep one concern per branch and PR.
- Format commit messages and PR titles as `type: description` (lowercase, no scope, no trailing period, no `(#123)` suffix). GitHub appends the PR number on squash merge.
- Keep PR titles short, roughly 45 characters or fewer before ` (#N)`, so GitHub does not clip the PR number.
- Keep PR descriptions short and plain, a few lines. No section headers.
- Do not use em dashes, en dashes, or emoji in commit messages, docs, comments, or UI strings (CI rejects them).
- For visual changes, include before and after screenshots in the PR description.
- State what macOS version and architecture you tested on, or note clearly what was not manually tested in Finder.

## Hard Constraints

- Keep the macOS 11.0 floor in `build-split.sh` and both `Info.plist` files. Gate newer APIs (such as `SMAppService`) behind `#available`.
- Keep `pathcop.app` free of external runtime dependencies and network access.
- Keep the FinderSync extension safe on right-click: no per-volume `stat()` or symlink resolution on the menu path, so a stalled share cannot freeze Finder.
- Never silently raise or remove the safety caps on tree depth, entry count, or clipboard content size.
