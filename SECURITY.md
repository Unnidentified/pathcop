# Security Policy

## Supported Versions

Security fixes are released on the latest `1.x` version on `main`.

| Version | Supported |
|---|---|
| `1.x` | Yes |
| `< 1.0` | No |

## Privilege Model and Trust Boundaries

`pathcop` ships an unprivileged macOS host app (`com.gefaass.pathcop`) and a sandboxed Finder Sync extension (`com.gefaass.pathcop.ext`). The extension runs under App Sandbox with read-only access to user-selected files plus temporary read-only exceptions for `/` and `/Volumes/` so context menus work across internal and external drives.

The host app and extension share settings through a local JSON file at `~/Library/Application Support/pathcop/prefs.json`. Neither binary makes network requests or runs elevated privileges.

Security-sensitive areas include:

- Path quoting in Copy Path when pasting paths into a shell
- File reading, symlink handling, and size limits in Copy Contents and Copy Tree
- Entitlements in `Resources/ext.entitlements`
- Packaging and ad-hoc code signing in `build.sh`, `build-split.sh`, and `release.sh`

## Reporting a Vulnerability

Please do not open a public GitHub issue for security vulnerabilities.

Instead, report vulnerabilities privately through [GitHub Security Advisories](https://github.com/Unnidentified/pathcop/security/advisories/new) on this repository. Include:

- A description of the issue and affected file
- Steps to reproduce
- Your macOS version and architecture (arm64 or x86_64)

You should expect an initial response acknowledging receipt, followed by investigation and a fix in a new release.
