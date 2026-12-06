#!/usr/bin/env python3
"""Fail if two tracked files are byte-identical, unless the group is allowlisted.

Duplicate pages drift apart and every fix has to be repeated (the 2026-11-27 deploy
rewrote one line in each copy of every weekly edition). Keep one canonical file and
turn the other into a redirect stub (see timeline-v5.html), or allowlist the group in
tools/duplicates-allowlist.json with a reason.

Run from the repo root: python3 tools/check_duplicates.py [REF]
With REF (a git commit), scans that commit's tree and ignores the allowlist.
"""
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWLIST = ROOT / "tools" / "duplicates-allowlist.json"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def digests(ref):
    out = defaultdict(list)
    if ref:
        for name in git("ls-tree", "-r", "--name-only", ref).decode().splitlines():
            data = git("show", f"{ref}:{name}")
            if data:
                out[hashlib.sha256(data).hexdigest()].append(name)
    else:
        for name in git("ls-files").decode().splitlines():
            path = ROOT / name
            if path.is_file() and path.stat().st_size:
                out[hashlib.sha256(path.read_bytes()).hexdigest()].append(name)
    return {h: sorted(p) for h, p in out.items() if len(p) > 1}


def main():
    ref = sys.argv[1] if len(sys.argv) > 1 else None
    groups = list(digests(ref).values())
    allowed = [] if ref else json.loads(ALLOWLIST.read_text())
    allowed_sets = [set(a["paths"]) for a in allowed]
    failed = False
    for paths in groups:
        if any(set(paths) <= a for a in allowed_sets):
            continue
        failed = True
        print(
            f"DUPLICATE: {' and '.join(paths)} are byte-identical. "
            "Fix: for pages, keep one file and replace the others with a redirect stub "
            "(meta refresh + canonical link, see timeline-v5.html); for assets, point every reference at one copy; "
            "or add the group with a reason to tools/duplicates-allowlist.json."
        )
    group_sets = [set(p) for p in groups]
    for entry in allowed:
        if not any(set(entry["paths"]) == g for g in group_sets):
            failed = True
            print(
                f"STALE ALLOWLIST ENTRY: {entry['paths']} is no longer an exact duplicate group. "
                "Fix: delete it from tools/duplicates-allowlist.json."
            )
    if failed:
        return 1
    print(f"ok: no un-allowlisted duplicate files ({len(groups)} duplicate group(s) scanned).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
