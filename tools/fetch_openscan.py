#!/usr/bin/env python3
"""Fetch the OpenScan mechanical design at the commit this project was checked against.

    python3 tools/fetch_openscan.py             # checkout into build/openscan-design (for the fit checks)
    python3 tools/fetch_openscan.py --copy-stl  # also refresh mechanical/openscan/ from it

Only the folders that are needed are downloaded (Mini and Midi V2.4, imaging unit, turntables, docs).
The files in mechanical/openscan/ are unchanged copies of OpenScan's STL files, renamed only to drop
" (Meshed)" and to make the capitalisation uniform.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mech.openscan import COMMIT, REPO  # noqa: E402

CHECKOUT = ROOT / "build/openscan-design"
TARGET = ROOT / "mechanical/openscan"
FOLDERS = ["files/Mini/V2.4", "files/Midi/V2.4", "files/Imaging-Unit", "files/turntables", "docs"]

# source folder -> target folder, and the files that are not copied
COPY = [
    ("files/Mini/V2.4/STL", "mini"),
    ("files/Midi/V2.4/STL", "midi"),
    ("files/Imaging-Unit/STL", "imaging-unit"),
    ("files/turntables/Mini_and_Classic/STL", "turntables-mini"),
    ("files/turntables/Midi/STL", "turntables-midi"),
]
SKIP = (
    "4-electronics-cover",      # replaced by mechanical/print/electronics-cover.stl
    "5-base-cover",             # replaced by mechanical/print/base-cover-*.stl
    "5-Light",                  # replaced by mechanical/print/light-polarizer-mask.stl
    "optional-",                # domes and the cutting guide
    "3-cog-wheel (Meshed)",     # older duplicate of the three cog wheels with a stated clearance
)


def git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd, check=True)


def fetch():
    if (CHECKOUT / ".git").exists():
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=CHECKOUT, capture_output=True, text=True).stdout.strip()
        if head == COMMIT:
            print(f"{CHECKOUT.relative_to(ROOT)} is already at {COMMIT[:10]}")
            return
    elif CHECKOUT.exists() or CHECKOUT.is_symlink():
        raise SystemExit(f"{CHECKOUT} exists and is not a git checkout; remove it first")
    else:
        CHECKOUT.parent.mkdir(parents=True, exist_ok=True)
        git("clone", "--filter=blob:none", "--no-checkout", REPO, str(CHECKOUT))
        git("sparse-checkout", "set", "--no-cone", *[f"/{f}/" for f in FOLDERS], cwd=CHECKOUT)
    git("fetch", "origin", COMMIT, cwd=CHECKOUT)
    git("checkout", "--detach", COMMIT, cwd=CHECKOUT)


def copy_stl():
    if TARGET.exists():
        for old in TARGET.rglob("*.stl"):
            old.unlink()
    total = 0
    for source, target in COPY:
        for path in sorted((CHECKOUT / source).glob("*.stl")):
            if path.name.startswith(SKIP):
                continue
            name = path.name.replace(" (Meshed)", "").replace("Turntable-", "turntable-")
            dest = TARGET / target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
            total += dest.stat().st_size
    print(f"copied to {TARGET.relative_to(ROOT)}: {total / 1e6:.1f} MB")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--copy-stl", action="store_true")
    args = ap.parse_args()
    fetch()
    if args.copy_stl:
        copy_stl()


if __name__ == "__main__":
    main()
