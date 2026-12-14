#!/usr/bin/env python3
"""Quality checks for the built site (run after tools/build.py). Standard library only.

  python3 tools/check.py

Fails (exit 1) on:
  - internal links / src that point to files that don't exist in dist/
  - <img> without an alt attribute
  - leftover {{ template tokens }}
  - pages missing <title>, meta description, or exactly one <h1>
  - target="_blank" links without rel="noopener"
  - inline <script> (blocked by our Content-Security-Policy) or inline on* handlers
  - http:// (non-HTTPS) resources
  - invalid JSON in data/
"""
from __future__ import annotations

import json
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, unquote

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
# Same as tools/build.py: set when checking a build made for a sub-path (GitHub Pages).
BASE = os.environ.get("SITE_BASE", "").rstrip("/")


class PageScan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.problems, self.ids = [], [], set()
        self.h1 = 0
        self.title = False
        self.desc = False
        self._script_inline = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        for k, v in a.items():
            if v and ("{{" in v or "}}" in v):
                self.problems.append(f"leftover template token in {tag} {k}=: {v[:60]}")
            if k.startswith("on"):
                self.problems.append(f"inline event handler {k}= on <{tag}>")
        if tag == "h1":
            self.h1 += 1
        if tag == "title":
            self.title = True
        if tag == "meta" and a.get("name") == "description" and a.get("content"):
            self.desc = True
        if tag == "img" and "alt" not in a:
            self.problems.append(f"<img src={a.get('src')}> missing alt")
        if tag == "a" and a.get("target") == "_blank" and "noopener" not in (a.get("rel") or ""):
            self.problems.append(f"target=_blank without rel=noopener: {a.get('href')}")
        if tag == "script":
            t = a.get("type", "")
            if "src" not in a and t != "application/ld+json":
                self._script_inline = True
        for attr in ("href", "src", "srcset"):
            v = a.get(attr)
            if not v:
                continue
            if attr == "srcset":
                v = v.split()[0]
            if v.startswith("http://") and tag != "a":
                self.problems.append(f"insecure resource {v}")
            self.refs.append(v)

    def handle_data(self, data):
        if self._script_inline and data.strip():
            self.problems.append("inline <script> (blocked by CSP)")
        if "{{" in data or "}}" in data:
            self.problems.append(f"leftover template token: {data.strip()[:60]}")

    def handle_endtag(self, tag):
        if tag == "script":
            self._script_inline = False


def resolve(ref: str, page: Path) -> tuple[Path | None, str]:
    u = urlparse(ref)
    if u.scheme or ref.startswith(("mailto:", "tel:", "#", "//")):
        return None, ""
    path = unquote(u.path)
    if BASE and path.startswith("/"):
        if not (path == BASE or path.startswith(BASE + "/")):
            return DIST / "__outside_base__", ""  # root-relative link that skipped the base path
        path = path[len(BASE):] or "/"
    target = (DIST / path.lstrip("/")) if path.startswith("/") else (page.parent / path)
    if path.endswith("/") or target.is_dir():
        target = target / "index.html"
    return target, u.fragment


def main() -> int:
    errors: list[str] = []
    for f in (ROOT / "data").glob("*.json"):
        try:
            json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"data/{f.name}: invalid JSON: {e}")

    if not DIST.exists():
        print("dist/ not found: run python3 tools/build.py first", file=sys.stderr)
        return 1

    pages = [p for p in DIST.rglob("*.html") if not p.name.startswith("_")]
    scans = {}
    for page in pages:
        text = page.read_text(encoding="utf-8")
        s = PageScan()
        s.feed(text)
        scans[page] = s
        rel = page.relative_to(DIST)
        if 'http-equiv="refresh"' in text:
            continue  # redirect stubs
        for p in s.problems:
            errors.append(f"{rel}: {p}")
        if not s.title:
            errors.append(f"{rel}: missing <title>")
        if not s.desc:
            errors.append(f"{rel}: missing meta description")
        if s.h1 != 1:
            errors.append(f"{rel}: has {s.h1} <h1> (expected 1)")

    for page, s in scans.items():
        rel = page.relative_to(DIST)
        for ref in s.refs:
            target, frag = resolve(ref, page)
            if target is None:
                continue
            if not target.exists():
                errors.append(f"{rel}: broken link {ref}")
            elif frag and target in scans and frag not in scans[target].ids:
                errors.append(f"{rel}: missing anchor #{frag} in {ref}")

    # YouTube IDs must look valid
    media = json.loads((ROOT / "data" / "media.json").read_text(encoding="utf-8"))
    for k, items in media.items():
        if isinstance(items, list):
            for v in items:
                if not re.fullmatch(r"[A-Za-z0-9_-]{11}", v.get("id", "")):
                    errors.append(f"data/media.json: {k}: bad YouTube id {v.get('id')!r}")

    if errors:
        print(f"✗ {len(errors)} problem(s):")
        for e in errors:
            print("  -", e)
        return 1
    print(f"✓ {len(pages)} HTML files checked, no problems found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
