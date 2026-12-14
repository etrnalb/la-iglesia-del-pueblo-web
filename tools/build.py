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
  {{ services }}                service-times list (in the page's language)
  {{ services:compact }}        service times, compact (footer)
  {{ events }}                  upcoming special events from data/events.json
  {{ json:site.name }}          value as a JSON string literal (for JSON-LD)

Languages: src/pages/*.html is Spanish (served at /slug/), src/pages/en/*.html is English
(served at /en/slug/). site.json "translations" pairs the Spanish and English slugs for the
language switch and hreflang links. In English pages, {{> header }} uses partials/header-en.html
when it exists.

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
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DATA = ROOT / "data"
DIST = ROOT / "dist"
# Sub-path the site is served from, e.g. "/la-iglesia-del-pueblo-web" on a GitHub Pages
# project URL. Leave empty when the site is on its own domain (laiglesiadelpueblo.org).
BASE = os.environ.get("SITE_BASE", "").rstrip("/")

TOKEN = re.compile(r"\{\{\s*(>?)\s*([\w.:-]+)\s*\}\}")
FRONT = re.compile(r"\A\s*<!--(.*?)-->", re.S)

TOP_NAV = ("inicio", "nosotros", "ministerios", "media", "eventos", "visitanos", "oracion")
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


def render_services(site: dict, compact: bool, page_lang: str = "es") -> str:
    rows = []
    for s in site["services"]:
        if page_lang == "en":
            day, time, name, lang = s["day_label_en"], s["time_en"], s["name_en"], ""
        else:
            day, time, name = s["day"], s["time"], s["name"]
            lang = ' lang="en"' if s.get("lang") == "en" else ""
        if compact:
            rows.append(f"<li>{esc(day)} {esc(time)} · <span{lang}>{esc(name)}</span></li>")
        else:
            rows.append(
                '<li class="service">'
                f'<span class="service__day">{esc(day)}</span>'
                f'<span class="service__time">{esc(time)}</span>'
                f'<span class="service__name"{lang}>{esc(name)}</span>'
                "</li>"
            )
    cls = "services-compact" if compact else "services"
    return f'<ul class="{cls}">' + "".join(rows) + "</ul>"


# ---------- Events ----------
MONTHS = {
    "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
           "septiembre", "octubre", "noviembre", "diciembre"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"],
}
WEEKDAYS = {
    "es": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}
EVENT_TEXT = {
    "es": {"add": "Agregar a mi calendario", "more": "Más información",
           "empty": "Por ahora no hay eventos especiales programados. Los anunciamos aquí y en nuestras redes sociales."},
    "en": {"add": "Add to my calendar", "more": "More information",
           "empty": "There are no special events scheduled right now. We announce them here and on social media."},
}
EVENT_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,60}")


def fmt_time(dt: datetime, lang: str) -> str:
    h = dt.hour % 12 or 12
    suffix = ("a.m." if dt.hour < 12 else "p.m.") if lang == "es" else ("AM" if dt.hour < 12 else "PM")
    return f"{h}:{dt.minute:02d} {suffix}"


def fmt_date(dt: datetime, lang: str) -> str:
    wd, month = WEEKDAYS[lang][dt.weekday()], MONTHS[lang][dt.month - 1]
    if lang == "es":
        return f"{wd} {dt.day} de {month}"
    return f"{wd}, {month} {dt.day}"


def pick(value, lang: str) -> str:
    """Event text may be {"es": ..., "en": ...} or a plain string used for both."""
    if isinstance(value, dict):
        return str(value.get(lang) or value.get("es") or value.get("en") or "")
    return str(value or "")


def load_events(path: Path, tz: ZoneInfo, now: datetime) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    out, seen = [], set()
    for i, e in enumerate(data.get("events", [])):
        where = f"data/events.json event #{i + 1}"
        eid = e.get("id", "")
        if not EVENT_ID.fullmatch(eid) or eid in seen:
            raise TemplateError(f"{where}: 'id' must be unique, lowercase letters, digits and dashes")
        seen.add(eid)
        try:
            start = datetime.fromisoformat(e["start"]).replace(tzinfo=tz)
            end = datetime.fromisoformat(e["end"]).replace(tzinfo=tz) if e.get("end") else start + timedelta(hours=2)
        except (KeyError, ValueError):
            raise TemplateError(f"{where}: 'start'/'end' must look like 2027-01-23T19:00")
        if end < start:
            raise TemplateError(f"{where}: ends before it starts")
        if e.get("audience", "both") not in ("es", "en", "both"):
            raise TemplateError(f"{where}: 'audience' must be es, en or both")
        if not pick(e.get("title"), "es"):
            raise TemplateError(f"{where}: missing 'title'")
        url = e.get("url", "")
        if url and not url.startswith(("https://", "/")):
            raise TemplateError(f"{where}: 'url' must start with https:// or /")
        if end < now:
            continue  # already over
        out.append({**e, "id": eid, "start": start, "end": end, "url": url,
                    "audience": e.get("audience", "both")})
    return sorted(out, key=lambda x: x["start"])


def events_for(events: list, lang: str) -> list:
    return [e for e in events if e["audience"] in (lang, "both")]


def event_page(lang: str) -> str:
    return "/en/events/" if lang == "en" else "/eventos/"


def render_events(events: list, lang: str) -> str:
    t = EVENT_TEXT[lang]
    items = []
    for e in events_for(events, lang):
        s, en = e["start"], e["end"]
        if s.date() == en.date():
            when = f"{fmt_date(s, lang)} · {fmt_time(s, lang)} – {fmt_time(en, lang)}"
        else:
            when = f"{fmt_date(s, lang)}, {fmt_time(s, lang)} – {fmt_date(en, lang)}, {fmt_time(en, lang)}"
        when = when[0].upper() + when[1:]
        parts = [
            f'<li class="event" data-end="{esc(en.astimezone(timezone.utc).isoformat())}">',
            '<div class="event__date" aria-hidden="true">'
            f'<span class="event__month">{esc(MONTHS[lang][s.month - 1][:3])}</span>'
            f'<span class="event__day">{s.day}</span></div>',
            '<div class="event__body">',
            f'<h3 class="event__title">{esc(pick(e["title"], lang))}</h3>',
            f'<p class="event__when"><time datetime="{esc(s.isoformat())}">{esc(when)}</time></p>',
        ]
        if e.get("location"):
            parts.append(f'<p class="event__where">{esc(pick(e["location"], lang))}</p>')
        if pick(e.get("description"), lang):
            parts.append(f'<p>{esc(pick(e["description"], lang))}</p>')
        links = [f'<a class="link-arrow" href="{event_page(lang)}{esc(e["id"])}.ics" download>{t["add"]}</a>']
        if e["url"]:
            ext = ' target="_blank" rel="noopener noreferrer"' if e["url"].startswith("https://") else ""
            links.append(f'<a class="link-arrow" href="{esc(e["url"])}"{ext}>{t["more"]}</a>')
        parts.append(f'<p class="event__links">{"".join(links)}</p></div></li>')
        items.append("".join(parts))
    hidden = " hidden" if items else ""
    listing = f'<ol class="event-list">{"".join(items)}</ol>' if items else ""
    return (f'<div class="events" data-events>{listing}'
            f'<p class="events__empty" data-events-empty{hidden}>{esc(t["empty"])}</p></div>')


def ics_text(value: str) -> str:
    return (value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r\n", "\\n").replace("\n", "\\n"))


def ics_fold(line: str) -> str:
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > (75 if not out else 74):
            out.append(cur.decode("utf-8"))
            cur = b""
        cur += b
    out.append(cur.decode("utf-8"))
    return "\r\n ".join(out)


def render_ics(e: dict, lang: str, site: dict, stamp: datetime) -> str:
    utc = lambda d: d.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    page_url = site["url"].rstrip("/") + event_page(lang)
    desc = pick(e.get("description"), lang)
    location = pick(e.get("location"), lang) or site["address"]["full"]
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:-//{site['name']}//Website//{lang.upper()}",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "BEGIN:VEVENT",
        f"UID:{e['id']}@laiglesiadelpueblo.org", f"DTSTAMP:{utc(stamp)}",
        f"DTSTART:{utc(e['start'])}", f"DTEND:{utc(e['end'])}",
        f"SUMMARY:{ics_text(pick(e['title'], lang))}", f"LOCATION:{ics_text(location)}",
    ]
    if desc:
        lines.append(f"DESCRIPTION:{ics_text(desc)}")
    lines += [f"URL:{page_url}", "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(ics_fold(l) for l in lines) + "\r\n"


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
            lang = ctx.get("page", {}).get("lang", "es")
            if lang != "es" and f"{name}-{lang}" in partials:
                name = f"{name}-{lang}"          # e.g. header-en.html on English pages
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
            return render_services(ctx["site"], name.endswith(":compact"), ctx["page"]["lang"])
        if name == "events":
            return render_events(ctx["events"], ctx["page"]["lang"])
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


def page_path(lang: str, slug: str) -> str:
    prefix = "/en" if lang == "en" else ""
    return f"{prefix}/" if slug == "index" else f"{prefix}/{slug}/"


def counterpart(site: dict, lang: str, slug: str) -> str | None:
    """Slug of the same page in the other language, if there is one."""
    pairs = site.get("translations", {})
    if lang == "es":
        return pairs.get(slug)
    return next((es for es, en in pairs.items() if en == slug), None)


def seo_links(site_url: str, path: str, slug: str, alternates: dict) -> str:
    if slug == "404":
        return '<meta name="robots" content="noindex">'
    root = site_url.rstrip("/")
    url = esc(root + path)
    out = [f'<link rel="canonical" href="{url}">', f'<meta property="og:url" content="{url}">']
    for lang, p in sorted(alternates.items()):
        out.append(f'<link rel="alternate" hreflang="{lang}" href="{esc(root + p)}">')
    if "es" in alternates:
        out.append(f'<link rel="alternate" hreflang="x-default" href="{esc(root + alternates["es"])}">')
    return "\n  ".join(out)


LANG_INFO = {
    "es": {"favicon": "/assets/img/favicon-32.png", "touch_icon": "/assets/img/apple-touch-icon.png",
           "locale": "es_US", "skip": "Saltar al contenido", "switch_label": "English",
           "switch_lang": "en", "switch_title": "Read this page in English"},
    "en": {"favicon": "/assets/img/favicon-pueblos-32.png", "touch_icon": "/assets/img/apple-touch-icon-pueblos.png",
           "locale": "en_US", "skip": "Skip to content", "switch_label": "Español",
           "switch_lang": "es", "switch_title": "Leer esta página en español"},
}


def main() -> int:
    site = json.loads((DATA / "site.json").read_text(encoding="utf-8"))
    media = json.loads((DATA / "media.json").read_text(encoding="utf-8"))
    partials = {p.stem: p.read_text(encoding="utf-8") for p in (SRC / "partials").glob("*.html")}
    layout = (SRC / "layout.html").read_text(encoding="utf-8")
    svc = {s["key"]: s for s in site["services"] if s.get("key")}
    tz = ZoneInfo(site.get("timezone", "America/Chicago"))
    now = datetime.now(tz)
    events_file = DATA / "events.json"
    try:
        events = load_events(events_file, tz, now) if events_file.exists() else []
    except TemplateError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 1

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(ROOT / "assets", DIST / "assets")
    for f in (SRC / "static").glob("*"):
        (DIST / f.name).write_text(with_base(f.read_text(encoding="utf-8")), encoding="utf-8")

    pages = [("es", p) for p in sorted((SRC / "pages").glob("*.html"))]
    pages += [("en", p) for p in sorted((SRC / "pages" / "en").glob("*.html"))]
    urls = []
    errors = 0
    for lang, page in pages:
        slug = page.stem
        path = page_path(lang, slug)
        try:
            meta, body = parse_front(page.read_text(encoding="utf-8"))
            base_ctx = {"site": site, "svc": svc}
            meta = {k: render_plain(v, base_ctx) for k, v in meta.items()}
            other_lang = LANG_INFO[lang]["switch_lang"]
            other = counterpart(site, lang, slug)
            if slug != "404" and other is None and slug not in site.get("translations", {}).values() \
                    and slug not in site.get("translations", {}):
                raise TemplateError("add this page to 'translations' in data/site.json")
            alternates = {lang: path}
            if other:
                alternates[other_lang] = page_path(other_lang, other)
            info = LANG_INFO[lang]
            switch_href = alternates.get(other_lang, page_path(other_lang, "index"))
            switch = (f'<a class="lang-switch" href="{esc(switch_href)}" hreflang="{other_lang}" '
                      f'lang="{other_lang}" title="{esc(info["switch_title"])}">{esc(info["switch_label"])}</a>')
            es_slug = slug if lang == "es" else (other or "")
            top, sub = nav_state(meta.get("nav", ""), es_slug)
            ctx = {
                "site": site,
                "svc": svc,
                "media": media,
                "events": events,
                "page": {**meta, "path": path, "lang": lang, "locale": info["locale"],
                         "skip": info["skip"], "home": page_path(lang, "index"),
                         "favicon": info["favicon"], "touch_icon": info["touch_icon"],
                         "brand": site["name_en"] if lang == "en" else site["name"],
                         "seo": seo_links(site["url"], path, slug, alternates),
                         "switch": switch},
                "nav": top,
                "sub": sub,
                "year": str(date.today().year),
            }
            inner = render(body, ctx, partials)
            # Insert the rendered body directly so data values are never rendered twice.
            marker = "\x00CONTENT\x00"
            out = render(layout, ctx, {**partials, "__content": marker}).replace(marker, inner)
        except TemplateError as e:
            print(f"ERROR {page.relative_to(SRC)}: {e}", file=sys.stderr)
            errors += 1
            continue
        dest = DIST / "404.html" if slug == "404" else DIST / path.lstrip("/") / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(with_base(out), encoding="utf-8")
        if slug != "404":
            urls.append(site["url"].rstrip("/") + path)

    # "Add to my calendar" files for each upcoming event, per language.
    for lang in ("es", "en"):
        folder = DIST / event_page(lang).strip("/")
        folder.mkdir(parents=True, exist_ok=True)
        for e in events_for(events, lang):
            (folder / f"{e['id']}.ics").write_bytes(render_ics(e, lang, site, now).encode("utf-8"))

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
