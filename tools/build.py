#!/usr/bin/env python3
"""Build the static site from src/ + data/ into dist/.

Standard library only — no npm, no pip. Run:  python3 tools/build.py
Then preview:                                 python3 -m http.server -d dist 8000

Template syntax (deliberately tiny):
  {{ site.phone }}            value from data/site.json (HTML-escaped)
  {{ page.title }}            value from the page's front matter
  {{> header }}               include src/partials/header.html
  {{ media:sermones }}        grid of videos from data/media.json
  {{ media:sermones:1 }}      only the first N videos
  {{ featured:sermones }}     large player for the newest video
  {{ services }}              service-times list
  {{ services:compact }}      service times, compact (footer)

Each page in src/pages/*.html starts with front matter:
  <!--
  title: Historia
  description: One sentence for search engines.
  nav: nosotros
  -->
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DATA = ROOT / "data"
DIST = ROOT / "dist"
# Sub-path the site is served from, e.g. "/la-iglesia-del-pueblo-web" on a GitHub Pages
# project URL. Leave empty when the site is on its own domain (laiglesiadelpueblo.org).
BASE = os.environ.get("SITE_BASE", "").rstrip("/")

TOKEN = re.compile(r"\{\{\s*(>?)\s*([\w.:-]+)\s*\}\}")
FRONT = re.compile(r"\A\s*<!--(.*?)-->", re.S)


def esc(v) -> str:
    return html.escape(str(v), quote=True)


def lookup(ctx: dict, dotted: str):
    cur = ctx
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            raise KeyError(dotted)
    return cur


def render_video_card(v: dict) -> str:
    vid = esc(v["id"])
    title = esc(v["title"])
    speaker = esc(v.get("speaker", ""))
    return (
        '<article class="video-card">'
        f'<button class="yt-lite" type="button" data-yt="{vid}" data-title="{title}" '
        f'aria-label="Reproducir: {title}">'
        f'<img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="" loading="lazy" '
        'width="480" height="360" decoding="async">'
        '<span class="yt-lite__play" aria-hidden="true"></span>'
        "</button>"
        '<div class="video-card__body">'
        f'<h3 class="video-card__title">{title}</h3>'
        f'<p class="video-card__meta">{speaker}</p>'
        "</div></article>"
    )


def render_media(media: dict, key: str, limit: int | None) -> str:
    items = media[key][:limit] if limit else media[key]
    cards = "\n".join(render_video_card(v) for v in items)
    return f'<div class="video-grid">\n{cards}\n</div>'


def render_featured(media: dict, key: str) -> str:
    v = media[key][0]
    vid, title = esc(v["id"]), esc(v["title"])
    return (
        '<div class="featured-video">'
        f'<button class="yt-lite yt-lite--featured" type="button" data-yt="{vid}" '
        f'data-title="{title}" aria-label="Reproducir: {title}">'
        f'<img src="https://i.ytimg.com/vi/{vid}/maxresdefault.jpg" alt="" loading="lazy" '
        'width="1280" height="720" decoding="async">'
        '<span class="yt-lite__play" aria-hidden="true"></span>'
        "</button>"
        f'<p class="featured-video__caption"><strong>{title}</strong> · {esc(v.get("speaker", ""))}</p>'
        "</div>"
    )


def render_services(site: dict, compact: bool) -> str:
    rows = []
    for s in site["services"]:
        lang = ' lang="en"' if s.get("lang") == "en" else ""
        if compact:
            rows.append(f"<li>{esc(s['day'])} {esc(s['time'])} · <span{lang}>{esc(s['name'])}</span></li>")
        else:
            rows.append(
                '<li class="service">'
                f'<span class="service__day">{esc(s["day"])}</span>'
                f'<span class="service__time">{esc(s["time"])}</span>'
                f'<span class="service__name"{lang}>{esc(s["name"])}</span>'
                "</li>"
            )
    cls = "services-compact" if compact else "services"
    return f'<ul class="{cls}">' + "".join(rows) + "</ul>"


def parse_front(text: str) -> tuple[dict, str]:
    m = FRONT.match(text)
    if not m:
        raise ValueError("missing front matter comment")
    meta = {}
    for line in m.group(1).strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def render(text: str, ctx: dict, partials: dict, depth: int = 0) -> str:
    if depth > 5:
        raise RecursionError("partials nested too deeply")

    def sub(m: re.Match) -> str:
        is_partial, name = m.group(1), m.group(2)
        if is_partial:
            return render(partials[name], ctx, partials, depth + 1)
        if name.startswith("media:"):
            parts = name.split(":")
            return render_media(ctx["media"], parts[1], int(parts[2]) if len(parts) > 2 else None)
        if name.startswith("featured:"):
            return render_featured(ctx["media"], name.split(":")[1])
        if name.startswith("services"):
            return render_services(ctx["site"], name.endswith(":compact"))
        if name.startswith("raw:"):  # trusted values (e.g. nav classes) — no escaping
            return str(lookup(ctx, name[4:]))
        return esc(lookup(ctx, name))

    return TOKEN.sub(sub, text)


def with_base(text: str) -> str:
    """Prefix root-relative URLs with BASE (no-op when BASE is empty)."""
    if not BASE:
        return text
    for attr in ('href="/', 'src="/', 'srcset="/', 'url=/', '"src": "/', '"start_url": "/'):
        text = text.replace(attr, attr[:-1] + BASE + "/")
    return text.replace(BASE + "//", "//")  # leave protocol-relative URLs alone


def main() -> int:
    site = json.loads((DATA / "site.json").read_text(encoding="utf-8"))
    media = json.loads((DATA / "media.json").read_text(encoding="utf-8"))
    partials = {p.stem: p.read_text(encoding="utf-8") for p in (SRC / "partials").glob("*.html")}
    layout = (SRC / "layout.html").read_text(encoding="utf-8")

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(ROOT / "assets", DIST / "assets")
    for f in (SRC / "static").glob("*"):
        (DIST / f.name).write_text(with_base(f.read_text(encoding="utf-8")), encoding="utf-8")

    pages = sorted((SRC / "pages").glob("*.html"))
    urls = []
    errors = 0
    for page in pages:
        meta, body = parse_front(page.read_text(encoding="utf-8"))
        slug = page.stem
        path = "/" if slug == "index" else f"/{slug}/"
        nav = {k: "" for k in ("inicio", "nosotros", "ministerios", "media", "visitanos", "oracion")}
        if meta.get("nav") in nav:
            nav[meta["nav"]] = ' aria-current="page"'
        ctx = {
            "site": site,
            "media": media,
            "page": {**meta, "path": path, "canonical": site["url"].rstrip("/") + path},
            "nav": nav,
            "year": str(date.today().year),
        }
        try:
            inner = render(body, ctx, partials)
            ctx["content"] = inner
            out = render(layout, {**ctx}, {**partials, "__content": inner})
        except KeyError as e:
            print(f"ERROR {page.name}: unknown token {e}", file=sys.stderr)
            errors += 1
            continue
        dest = DIST / ("index.html" if slug == "index" else f"{slug}/index.html")
        if slug == "404":
            dest = DIST / "404.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(with_base(out), encoding="utf-8")
        if slug != "404":
            urls.append(ctx["page"]["canonical"])

    # Old WordPress URLs -> new pages (GitHub Pages has no server redirects).
    for old, new in site.get("redirects", {}).items():
        d = DIST / old
        d.mkdir(parents=True, exist_ok=True)
        target = esc(new)
        (d / "index.html").write_text(with_base(
            '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
            f'<title>Redirigiendo…</title><meta http-equiv="refresh" content="0; url={target}">'
            f'<link rel="canonical" href="{target}"><meta name="robots" content="noindex"></head>'
            f'<body><p><a href="{target}">Continuar</a></p></body></html>\n'), encoding="utf-8")

    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sitemap += [f"  <url><loc>{esc(u)}</loc></url>" for u in urls]
    sitemap.append("</urlset>")
    (DIST / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {site['url'].rstrip('/')}/sitemap.xml\n", encoding="utf-8")

    print(f"Built {len(pages) - errors} pages into {DIST.relative_to(ROOT)}/")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
