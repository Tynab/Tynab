#!/usr/bin/env python3
"""Check the update manifests that the Tynab desktop apps read.

Each app has three files, named after the app (for example "ver/Rebar Weight"):

  app/<name>  https URL of the MSI on a GitHub release of that app
  ver/<name>  version of that MSI, for example 22.11.24
  sha/<name>  SHA-256 of that MSI, 64 hex characters

Run it with no arguments to check the format of every file. Add
--verify-downloads to also download every MSI and compare its SHA-256
with sha/<name>.
"""
import argparse
import hashlib
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Apps that were removed. Their files stay so that copies already installed
# do not fail on startup: old builds see the same version and do nothing.
# Keep ver/ at the value below and never add a newer version for them.
RETIRED = {
    "Hajime Slab": "22.10.20",
    "Juutaku Slab": "22.10.20",
    "Sumirin Slab": "22.10.20",
}

VER_RE = re.compile(r"\d+(\.\d+){1,3}")
SHA_RE = re.compile(r"[0-9a-f]{64}")
URL_RE = re.compile(
    r"https://github\.com/Tynab/(?P<repo>[A-Za-z0-9._-]+)/releases/download/"
    r"v(?P<tag>\d+(\.\d+){1,3})/[A-Za-z0-9._()-]+\.msi"
)


def read(path: pathlib.Path, errors: list) -> str:
    raw = path.read_bytes()
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError:
        errors.append(f"{path.relative_to(ROOT)}: not plain ASCII")
        return ""
    if text != text.strip():
        errors.append(f"{path.relative_to(ROOT)}: has spaces or a line break at the start or end")
    return text.strip()


def sha256_of_url(url: str) -> str:
    digest = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=120) as resp:
        for chunk in iter(lambda: resp.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verify-downloads", action="store_true",
                        help="download every MSI and compare its SHA-256")
    args = parser.parse_args()

    errors: list = []
    names = set()
    for folder in ("app", "ver", "sha"):
        d = ROOT / folder
        if d.is_dir():
            names |= {p.name for p in d.iterdir() if p.is_file()}

    for name in sorted(names):
        app, ver, sha = (ROOT / f / name for f in ("app", "ver", "sha"))
        if name in RETIRED:
            if not ver.is_file() or read(ver, errors) != RETIRED[name]:
                errors.append(f"ver/{name}: retired app, must stay {RETIRED[name]}")
            if not app.is_file():
                errors.append(f"app/{name}: retired app, file must stay")
            continue

        missing = [f"{f}/{name}" for f, p in (("app", app), ("ver", ver), ("sha", sha)) if not p.is_file()]
        if missing:
            errors.append(f"{name}: missing {', '.join(missing)}")
            continue

        url, version, digest = read(app, errors), read(ver, errors), read(sha, errors)
        if not VER_RE.fullmatch(version):
            errors.append(f"ver/{name}: '{version}' is not a version like 22.11.24")
        if not SHA_RE.fullmatch(digest):
            errors.append(f"sha/{name}: must be 64 lowercase hex characters")
        match = URL_RE.fullmatch(url)
        if not match:
            errors.append(f"app/{name}: not a GitHub release URL of an .msi under github.com/Tynab")
        elif match.group("tag") != version:
            errors.append(f"app/{name}: release tag v{match.group('tag')} does not match ver {version}")

        if args.verify_downloads and match and SHA_RE.fullmatch(digest):
            try:
                actual = sha256_of_url(url)
            except Exception as exc:  # network errors are failures here too
                errors.append(f"app/{name}: download failed: {exc}")
            else:
                if actual != digest:
                    errors.append(f"sha/{name}: {digest} but the MSI is {actual}")
                else:
                    print(f"ok  {name}")

    for err in errors:
        print(f"error: {err}", file=sys.stderr)
    print(f"{len(names)} apps checked, {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
