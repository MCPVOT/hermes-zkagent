#!/usr/bin/env python3
"""Download the pinned zkagent release, verify its checksum, install it.

    python3 scripts/install-zkagent.py            # install to ~/.local/bin
    python3 scripts/install-zkagent.py --dir DEST

The checksums below are the SHA256SUMS published with the release, pasted here so the
plugin's install step is reproducible without trusting the network twice. A mismatch is a
hard stop: nothing is written to DEST unless the digest matches.

This is a fetch at setup from the upstream project's own release, pinned by checksum and
version, as the catalog rules allow. No binary is stored in this repository.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import platform
import stat
import sys
import urllib.request
from pathlib import Path

VERSION = "v0.6.0+2026-12-26"
REPO = "MCPVOT/zkagent"

# name -> (asset, sha256), from the release's SHA256SUMS
ASSETS = {
    "linux-x86_64": ("zkagent-linux-x86_64", "3bc88d5a6415a372de3c9e8a26eab4474f38b32b82185a44633ee985056c7c12"),
    "linux-aarch64": ("zkagent-linux-aarch64", "97a68ba48e1a1e8d2507ef863fbd37ebaa2379d2e4ff44daf073566b738bfc74"),
    "macos-aarch64": ("zkagent-macos-aarch64", "5a63f4e79413393fbe6a22d27ab5381c9d5cde01a9521a1c3028740480b3a2ae"),
    "macos-x86_64": ("zkagent-macos-x86_64", "be1258e80f635add083bc2e6a33631633733d530fbaf8a0854d883d80ce6a401"),
    "windows-x86_64": ("zkagent-windows-x86_64.exe", "0de4d0d6230e8cc3c46f3e8698cb26852fec5a3c52a329c75d77313185d6a1f7"),
}


def current_asset() -> str:
    system = platform.system().lower()
    machine = platform.machine().lower()
    if system == "windows" and machine in ("amd64", "x86_64"):
        return "windows-x86_64"
    if system == "linux" and machine in ("amd64", "x86_64"):
        return "linux-x86_64"
    if system == "linux" and machine in ("arm64", "aarch64"):
        return "linux-aarch64"
    if system == "darwin" and machine in ("arm64", "aarch64"):
        return "macos-aarch64"
    if system == "darwin" and machine in ("x86_64", "amd64"):
        return "macos-x86_64"
    raise SystemExit(f"no pinned asset for {system}/{machine}; build from source instead: "
                     f"https://github.com/{REPO}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default=str(Path.home() / ".local" / "bin"))
    parser.add_argument("--asset", default=None, help="override the detected asset key")
    parser.add_argument("--check", action="store_true", help="verify only, do not install")
    args = parser.parse_args()

    key = args.asset or current_asset()
    if key not in ASSETS:
        raise SystemExit(f"unknown asset {key!r}; choose from {', '.join(ASSETS)}")
    name, expected = ASSETS[key]

    url = f"https://github.com/{REPO}/releases/download/{VERSION}/{name}"
    print(f"fetch  {url}")
    with urllib.request.urlopen(url, timeout=120) as response:
        data = response.read()

    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        print(f"FAIL   checksum mismatch\n       expected {expected}\n       got      {digest}")
        return 1
    print(f"ok     sha256 {digest}")

    if args.check:
        return 0

    dest = Path(args.dir).expanduser()
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / ("zkagent.exe" if key.startswith("windows") else "zkagent")
    tmp = target.with_suffix(".download")
    tmp.write_bytes(data)
    tmp.chmod(tmp.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    os.replace(tmp, target)
    print(f"install {target}")
    print(f"set ZKAGENT_BIN={target} if {dest} is not on PATH")
    return 0


if __name__ == "__main__":
    sys.exit(main())
