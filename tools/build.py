#!/usr/bin/env python3
"""Build the static site from src/ + data/ into dist/.

Standard library only — no npm, no pip. Run:  python3 tools/build.py
Then preview:                                 python3 -m http.server -d dist 8000

Template syntax (deliberately tiny):
  {{ site.phone }}              value from data/site.json (HTML-escaped)
  {{ svc.english.time }}        a service from data/site.json "services" by its "key"
  {{ page.title }}              value from the page's front matter
  {{> header }}                 include src/partials/header.html
  {{ media:sermones }}          grid of videos from data/media.json
  {{ media:sermones:6 }}        only the first N videos
  {{ media:sermones:rest }}     all but the first (when the first is shown as featured)
  {{ featured:sermones }}       large player for the newest video (lazy-loaded)
  {{ featured:sermones:eager }} same, for when it is at the top of the page
  {{ services }}                service-times list
  {{ services:compact }}        service times, compact (footer)
  {{ json:site.name }}          value as a JSON string literal (for JSON-LD)

Front matter values (title, description) may use plain {{ site.* }} / {{ svc.* }} tokens too.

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

TOP_NAV = ("inicio", "nosotros", "ministerios", "media", "visitanos", "oracion")
SUB_NAV = ("historia", "lo-que-creemos", "pastores", "credo")


class TemplateError(Exception):
    pass


def esc(v) -> str:
    return html.escape(str(v), quote=True)


def lookup(ctx: dict, dotted: str):
    cur = ctx
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            raise TemplateError(f"unknown token {{{{ {dotted} }}}}")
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


def media_list(media: dict, key: str) -> list:
    items = media.get(key)
    if not isinstance(items, list):
        raise TemplateError(f"data/media.json has no list named {key!r}")
    return items


def render_grid(items: list) -> str:
    cards = "\n".join(render_video_card(v) for v in items)
    return f'<div class="video-grid">\n{cards}\n</div>'


def render_featured(media: dict, key: str, eager: bool) -> str:
    items = media_list(media, key)
    if not items:
        return ""
    v = items[0]
    vid, title = esc(v["id"]), esc(v["title"])
    loading = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (
        '<div class="featured-video">'
        f'<button class="yt-lite yt-lite--featured" type="button" data-yt="{vid}" '
        f'data-title="{title}" aria-label="Reproducir: {title}">'
        f'<img src="https://i.ytimg.com/vi/{vid}/maxresdefault.jpg" alt="" {loading} '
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


def json_literal(value) -> str:
    # Safe inside <script type="application/ld+json">: "</" can't close the tag.
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def parse_front(text: str) -> tuple[dict, str]:
    m = FRONT.match(text)
    if not m:
        raise TemplateError("missing front matter comment")
    meta = {}
    for line in m.group(1).strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def render_plain(text: str, ctx: dict) -> str:
    """Fill {{ a.b }} tokens with unescaped values (front matter; escaped later on output)."""
    def sub(m: re.Match) -> str:
        if m.group(1) or ":" in m.group(2):
            raise TemplateError(f"only plain value tokens allowed in front matter: {m.group(0)}")
        return str(lookup(ctx, m.group(2)))
    return TOKEN.sub(sub, text)


def render(text: str, ctx: dict, partials: dict, depth: int = 0) -> str:
    if depth > 5:
        raise TemplateError("partials nested too deeply")

    def sub(m: re.Match) -> str:
        is_partial, name = m.group(1), m.group(2)
        if is_partial:
            if name not in partials:
                raise TemplateError(f"unknown partial {name!r}")
            return render(partials[name], ctx, partials, depth + 1)
        parts = name.split(":")
        kind = parts[0]
        if kind == "media" and len(parts) in (2, 3):
            items = media_list(ctx["media"], parts[1])
            if len(parts) == 3:
                if parts[2] == "rest":          # everything after the featured (first) video
                    items = items[1:]
                elif parts[2].isdigit():
                    items = items[: int(parts[2])]
                else:
                    raise TemplateError(f"bad option in {m.group(0)}")
            return render_grid(items)
        if kind == "featured" and len(parts) in (2, 3):
            return render_featured(ctx["media"], parts[1], parts[2:] == ["eager"])
        if name in ("services", "services:compact"):
            return render_services(ctx["site"], name.endswith(":compact"))
        if kind == "json" and len(parts) == 2:
            return json_literal(lookup(ctx, parts[1]))
        if kind == "raw" and len(parts) == 2:  # trusted, build-generated values only
            return str(lookup(ctx, parts[1]))
        if len(parts) != 1:
            raise TemplateError(f"unknown token {m.group(0)}")
        return esc(lookup(ctx, name))

    return TOKEN.sub(sub, text)


def with_base(text: str) -> str:
    """Prefix root-relative URLs with BASE (no-op when BASE is empty)."""
    if not BASE:
        return text
    for attr in ('href="/', 'src="/', 'srcset="/', 'url=/', '"src": "/', '"start_url": "/'):
        text = text.replace(attr, attr[:-1] + BASE + "/")
    return text.replace(BASE + "//", "//")  # leave protocol-relative URLs alone


def nav_state(nav: str, slug: str) -> tuple[dict, dict]:
    top = {k: "" for k in TOP_NAV}
    sub = {k: "" for k in SUB_NAV}
    if nav == "nosotros":
        top["nosotros"] = " data-current"          # styling only; the real link gets aria-current
    elif nav in top:
        top[nav] = ' aria-current="page"'
    if slug in sub:
        sub[slug] = ' aria-current="page"'
    return top, sub


def seo_links(site_url: str, path: str, slug: str) -> str:
    if slug == "404":
        return '<meta name="robots" content="noindex">'
    url = esc(site_url.rstrip("/") + path)
    return f'<link rel="canonical" href="{url}">\n  <meta property="og:url" content="{url}">'


def main() -> int:
    site = json.loads((DATA / "site.json").read_text(encoding="utf-8"))
    media = json.loads((DATA / "media.json").read_text(encoding="utf-8"))
    partials = {p.stem: p.read_text(encoding="utf-8") for p in (SRC / "partials").glob("*.html")}
    layout = (SRC / "layout.html").read_text(encoding="utf-8")
    svc = {s["key"]: s for s in site["services"] if s.get("key")}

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
        slug = page.stem
        path = "/" if slug == "index" else f"/{slug}/"
        try:
            meta, body = parse_front(page.read_text(encoding="utf-8"))
            base_ctx = {"site": site, "svc": svc}
            meta = {k: render_plain(v, base_ctx) for k, v in meta.items()}
            top, sub = nav_state(meta.get("nav", ""), slug)
            ctx = {
                "site": site,
                "svc": svc,
                "media": media,
                "page": {**meta, "path": path, "seo": seo_links(site["url"], path, slug)},
                "nav": top,
                "sub": sub,
                "year": str(date.today().year),
            }
            inner = render(body, ctx, partials)
            # Insert the rendered body directly so data values are never rendered twice.
            marker = "\x00CONTENT\x00"
            out = render(layout, ctx, {**partials, "__content": marker}).replace(marker, inner)
        except TemplateError as e:
            print(f"ERROR {page.name}: {e}", file=sys.stderr)
            errors += 1
            continue
        dest = DIST / "404.html" if slug == "404" else DIST / ("index.html" if slug == "index" else f"{slug}/index.html")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(with_base(out), encoding="utf-8")
        if slug != "404":
            urls.append(site["url"].rstrip("/") + path)

    # Old WordPress URLs -> new pages (GitHub Pages has no server redirects).
    for old, new in site.get("redirects", {}).items():
        d = DIST / old
        d.mkdir(parents=True, exist_ok=True)
        target = esc(new)
        canonical = esc(site["url"].rstrip("/") + new)
        (d / "index.html").write_text(with_base(
            '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
            f'<title>Redirigiendo…</title><meta http-equiv="refresh" content="0; url={target}">'
            f'<link rel="canonical" href="{canonical}"><meta name="robots" content="noindex"></head>'
            f'<body><p><a href="{target}">Continuar</a></p></body></html>\n'), encoding="utf-8")

    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sitemap += [f"  <url><loc>{esc(u)}</loc></url>" for u in urls]
    sitemap.append("</urlset>")
    (DIST / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {site['url'].rstrip('/')}/sitemap.xml\n", encoding="utf-8")

    print(f"Built {len(pages) - errors} pages into {DIST.relative_to(ROOT)}/" + (f" (base {BASE})" if BASE else ""))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
