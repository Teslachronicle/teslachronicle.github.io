#!/usr/bin/env python3
"""Fail if an HTML file links (href/src/srcset/poster) to a relative path that is not in the repo.

Run from the repo root: python3 tools/check_links.py
"""
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
URL_ATTRS = {"href", "src", "poster", "data-src"}
SKIP_DIRS = {".git", "node_modules"}


class Refs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.refs = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if not value:
                continue
            if name in URL_ATTRS:
                self.refs.append((tag, name, value.strip()))
            elif name == "srcset":
                for part in value.split(","):
                    if part.strip():
                        self.refs.append((tag, name, part.strip().split()[0]))


def is_local(ref):
    parts = urlsplit(ref)
    return not parts.scheme and not parts.netloc and bool(parts.path)


def resolve(page, ref):
    path = unquote(urlsplit(ref).path)
    base = ROOT if path.startswith("/") else page.parent
    target = (base / path.lstrip("/")).resolve()
    return target / "index.html" if target.is_dir() else target


def main():
    problems = []
    for page in sorted(ROOT.rglob("*.html")):
        if SKIP_DIRS & set(page.relative_to(ROOT).parts):
            continue
        parser = Refs()
        parser.feed(page.read_text(encoding="utf-8", errors="replace"))
        for tag, attr, ref in parser.refs:
            if is_local(ref) and not resolve(page, ref).exists():
                problems.append((page.relative_to(ROOT), tag, attr, ref))
    for page, tag, attr, ref in problems:
        print(
            f'{page}: <{tag} {attr}="{ref}"> does not exist in the deploy bundle. '
            "Fix: link to the original public source URL (https://...), "
            "or add the file to the deploy bundle (build_deploy.py includes)."
        )
    if problems:
        print(f"\n{len(problems)} broken relative link(s).")
        return 1
    print("ok: every relative href/src/srcset in *.html resolves to a file.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
