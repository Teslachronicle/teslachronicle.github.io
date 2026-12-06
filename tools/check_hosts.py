#!/usr/bin/env python3
"""Fail if any tracked text file points at a github.io host other than the canonical one.

Self-links (canonical, og:url, og:image, sitemap and share URLs) must all use
https://teslachronicle.github.io. The site once shipped with
samcbjoejoe.github.io/tesla-chronicle in 15 files (commit 594480d).

Run from the repo root: python3 tools/check_hosts.py [REF]
With REF (a git commit), scans that commit's tree instead of the working tree.
"""
import re
import subprocess
import sys
from pathlib import Path

CANONICAL = "teslachronicle.github.io"
HOST_RE = re.compile(r"(?<![A-Za-z0-9.-])([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.github\.io)\b", re.I)
TEXT_SUFFIXES = {".html", ".json", ".md", ".css", ".js", ".xml", ".txt", ".yml", ".yaml", ".svg"}
ROOT = Path(__file__).resolve().parent.parent


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def files(ref):
    if ref:
        names = git("ls-tree", "-r", "--name-only", ref).decode().splitlines()
        return [(n, git("show", f"{ref}:{n}").decode("utf-8", "replace")) for n in names if Path(n).suffix in TEXT_SUFFIXES]
    names = git("ls-files").decode().splitlines()
    return [(n, (ROOT / n).read_text("utf-8", "replace")) for n in names if Path(n).suffix in TEXT_SUFFIXES and (ROOT / n).exists()]


def main():
    ref = sys.argv[1] if len(sys.argv) > 1 else None
    bad = []
    for name, text in files(ref):
        hosts = {h.lower() for h in HOST_RE.findall(text)} - {CANONICAL}
        if hosts:
            bad.append((name, sorted(hosts)))
    for name, hosts in bad:
        print(
            f"{name}: links to {', '.join(hosts)}. "
            f"Fix: use https://{CANONICAL}/ for every self-link "
            "(build once with build_deploy.py --base-url https://teslachronicle.github.io)."
        )
    if bad:
        print(f"\n{len(bad)} file(s) use a non-canonical github.io host.")
        return 1
    print(f"ok: every github.io host in the tree is {CANONICAL}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
