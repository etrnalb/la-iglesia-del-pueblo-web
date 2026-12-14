#!/usr/bin/env python3
"""Add new uploads from the church's YouTube channels to data/media.json.

Standard library only, no API key: it reads each channel's public RSS feed
(the 15 newest videos). Channels are listed in data/site.json → "youtube_channels".

  python3 tools/update_videos.py            # update data/media.json
  python3 tools/update_videos.py --dry-run  # only show what would change

Rules
- Spanish channel (es): worship/alabanza → "adoracion"; a pastor's sermon → "sermones".
- English channel (en): a pastor's sermon → "sermons_en". Worship videos are skipped.
- Anything else (announcements, untitled uploads) is skipped and listed in the output.
- Titles are cut at the first "|" ("El Regalo De Su Paz | Pastor Ruben Villarreal | EN VIVO"
  → title "El Regalo De Su Paz", speaker "Pastor Ruben Villarreal").
- The same sermon is often uploaded several times (Saturday live, Sunday live, pre-recorded).
  Only one entry per title is kept: the newest upload replaces an older one that this script
  added. Videos added by hand (no "published" field) are never replaced.
- Each list keeps at most MAX_PER_LIST videos (oldest automatic ones are dropped first).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "data" / "site.json"
MEDIA = ROOT / "data" / "media.json"
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id={}"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
MAX_PER_LIST = 60
VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
CHANNEL_ID = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
WORSHIP = re.compile(r"worship|alabanza|adoraci[oó]n|coritos", re.I)
SERMON = re.compile(r"\bpastor\b|predica|preaching|sermon|serm[oó]n", re.I)


def norm(title: str) -> str:
    t = unicodedata.normalize("NFKD", title.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def fetch(channel_id: str) -> list[dict]:
    req = urllib.request.Request(FEED.format(channel_id), headers={"User-Agent": "church-site-video-updater/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        root = ET.fromstring(r.read())
    out = []
    for e in root.findall("a:entry", NS):
        vid = (e.findtext("yt:videoId", "", NS) or "").strip()
        title = (e.findtext("a:title", "", NS) or "").strip()
        published = (e.findtext("a:published", "", NS) or "").strip()
        if VIDEO_ID.match(vid) and published:
            out.append({"id": vid, "raw": title, "published": published, "date": published[:10]})
    return out


def classify(lang: str, raw: str) -> tuple[str | None, str, str]:
    """Return (list_name or None, title, speaker)."""
    parts = [p.strip() for p in raw.split("|")]
    title = re.sub(r"\s+", " ", parts[0])
    if len(title) < 3:
        return None, raw, ""
    rest = parts[1:]
    speaker = next((p for p in rest if re.search(r"\bpastor\b", p, re.I)), "")
    if WORSHIP.search(raw):
        if lang != "es":
            return None, title, speaker
        return "adoracion", title, speaker or ("Pueblo's Worship" if "worship" in raw.lower() else "La Iglesia del Pueblo")
    if SERMON.search(raw):
        return ("sermones" if lang == "es" else "sermons_en"), title, speaker
    return None, title, speaker


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    site = json.loads(SITE.read_text(encoding="utf-8"))
    media = json.loads(MEDIA.read_text(encoding="utf-8"))
    known_ids = {v["id"] for k, items in media.items() if isinstance(items, list) for v in items}

    changes: list[str] = []
    failures = 0
    for lang, ch in site.get("youtube_channels", {}).items():
        if not CHANNEL_ID.match(ch.get("id", "")):
            print(f"! {lang}: invalid channel id {ch.get('id')!r}", file=sys.stderr)
            failures += 1
            continue
        try:
            videos = fetch(ch["id"])
        except Exception as e:  # network / parse problems: skip this channel, keep going
            print(f"! {lang} ({ch.get('handle')}): could not read feed: {e}", file=sys.stderr)
            failures += 1
            continue

        # Oldest first, so a newer copy of the same sermon replaces an older one.
        for v in sorted(videos, key=lambda x: x["published"]):
            if v["id"] in known_ids:
                continue
            target, title, speaker = classify(lang, v["raw"])
            if target is None:
                print(f"  skip [{lang}] {v['date']} {v['raw']}")
                continue
            items = media.setdefault(target, [])
            same = next((x for x in items if norm(x["title"]) == norm(title)), None)
            if same is not None:
                if "published" in same and v["published"] > same["published"]:
                    changes.append(f"~ {target}: {title} ({same['id']} → {v['id']})")
                    known_ids.discard(same["id"])
                    same.update(id=v["id"], date=v["date"], published=v["published"],
                                speaker=speaker or same.get("speaker", ""))
                    known_ids.add(v["id"])
                continue  # hand-added or newer entry already there
            items.insert(0, {"id": v["id"], "title": title, "speaker": speaker,
                             "date": v["date"], "published": v["published"]})
            known_ids.add(v["id"])
            changes.append(f"+ {target}: {v['date']} {title}")

    for key, items in media.items():
        if not isinstance(items, list):
            continue
        # Dated entries newest first; undated (older, hand-added) entries keep their order after them.
        auto = sorted((x for x in items if "published" in x), key=lambda x: x["published"], reverse=True)
        manual = [x for x in items if "published" not in x]
        items[:] = (auto + manual)[:MAX_PER_LIST]

    for c in changes:
        print(c)
    print(f"{len(changes)} change(s)" + (" (dry run)" if args.dry_run else ""))

    if changes and not args.dry_run:
        MEDIA.write_text(json.dumps(media, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"changed={'true' if changes and not args.dry_run else 'false'}\n")

    total = len(site.get("youtube_channels", {}))
    return 1 if total and failures == total else 0  # fail only if every feed failed


if __name__ == "__main__":
    sys.exit(main())
