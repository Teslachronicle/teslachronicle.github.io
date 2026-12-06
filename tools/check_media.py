#!/usr/bin/env python3
"""Fail on media/web images nothing uses, and on event photos missing a size.

A stem is "used" when an event's `image` points at it or it is a key of the FOCUS map
in index.html (the hero photos). Every used stem needs all three derivatives the
reader asks for: <stem>-640.webp, -1024.webp, -1600.webp.

Run from the repo root: python3 tools/check_media.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "media" / "web"
SIZES = ("640", "1024", "1600")
DERIVATIVE = re.compile(r"^(?P<stem>.+)-(?P<size>640|1024|1600)\.webp$")


def event_stems():
    events = json.loads((ROOT / "events.json").read_text(encoding="utf-8"))["events"]
    # The reader treats a missing image, null and the legacy "none" string alike (hasImage in index.html).
    return {Path(e["image"]).stem for e in events if e.get("image") and e["image"].lower() != "none"}


def focus_stems():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    block = re.search(r"var FOCUS = \{(.*?)\};", html, re.S)
    if not block:
        sys.exit("check_media: could not find `var FOCUS = {...}` in index.html. Fix: update tools/check_media.py if the map moved.")
    return set(re.findall(r'"([a-z0-9-]+)"\s*:', block.group(1)))


def main():
    present = {}
    for f in sorted(WEB.glob("*.webp")):
        m = DERIVATIVE.match(f.name)
        if m:
            present.setdefault(m["stem"], set()).add(m["size"])
        else:
            print(f"media/web/{f.name}: not named <stem>-640|1024|1600.webp. Fix: rename it or delete it.")
            return 1
    used = event_stems() | focus_stems()
    problems = []
    for stem in sorted(set(present) - used):
        problems.append(
            f"media/web/{stem}-*.webp: no event `image` and no FOCUS entry uses '{stem}'. "
            "Fix: delete the files, or reference them from an event in events.json or from FOCUS in index.html."
        )
    for stem in sorted(used):
        missing = [s for s in SIZES if s not in present.get(stem, set())]
        if missing:
            problems.append(
                f"'{stem}' is used (events.json or FOCUS) but media/web is missing size(s) {', '.join(missing)}. "
                f"Fix: generate {', '.join(f'{stem}-{s}.webp' for s in missing)}."
            )
    for p in problems:
        print(p)
    if problems:
        print(f"\n{len(problems)} media problem(s).")
        return 1
    print(f"ok: {len(present)} media/web stems, all referenced and complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
