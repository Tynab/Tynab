# Update manifests

The desktop apps check for updates by reading three small files from this
repository on `main`, through `raw.githubusercontent.com`:

| File | Content | Example |
| --- | --- | --- |
| `app/<App Name>` | https URL of the `.msi` on the app's GitHub release | `https://github.com/Tynab/Rebar-Weight/releases/download/v22.11.10/Rebar.Weight.Setup.msi` |
| `ver/<App Name>` | Version of that MSI | `22.11.10` |
| `sha/<App Name>` | SHA-256 of that MSI, lowercase hex | `ede337b6…` (64 characters) |

Rules:

- One line, no line break at the end, plain ASCII.
- The release tag in the URL is `v` followed by the same version as `ver/`.
- The file name is the app name exactly as in the app's `link_ver` resource,
  spaces and brackets included.

## What the apps do with them

Builds that include the update check from the `fix/update-integrity`
branches:

1. Read `ver/`. They offer an update only when it is a valid version that is
   newer than their own (`22.12.1` is newer than `22.11.24`).
2. Read `app/` and `sha/`. They only accept an https URL of an `.msi` on a
   `github.com/Tynab/...` release, and a 64-character SHA-256.
3. Download the MSI, compute its SHA-256, and run it only if it matches
   `sha/`. Otherwise they delete the file and show an error.
4. Any network error or timeout (10 seconds) means "no update this time". The
   app keeps working.

Older builds compare versions with a plain text search and ignore `sha/`.
They keep working with these files.

## Releasing a new version of an app

1. Build the MSI and attach it to a GitHub release tagged `v<version>` in the
   app's repository.
2. Download it from the release (not the local build), then get its hash:
   `sha256sum "Rebar.Weight.Setup.msi"` (Linux/macOS) or
   `Get-FileHash .\Rebar.Weight.Setup.msi -Algorithm SHA256` (PowerShell; write
   the result in lowercase).
3. On a branch, update `app/`, `ver/` and `sha/` together and open a pull
   request. The "Check update manifests" workflow downloads the MSI and checks
   the hash.
4. Merge only when the check passes. Installed apps see the update from then
   on.

Never change a published MSI in place: make a new release with a new version.

## Removed apps

`Hajime Slab`, `Juutaku Slab` and `Sumirin Slab` were removed in 2022. Their
`app/` and `ver/` files were restored with their last values so that copies
still installed see "no update" instead of an error on startup. Do not change
them. `tools/check_manifests.py` lists them in `RETIRED`.
