# La Iglesia del Pueblo — sitio web

New website for **La Iglesia del Pueblo**, 1600 Pasadena Blvd, Pasadena, TX 77502.
It replaces the WordPress site at laiglesiadelpueblo.org with a fast, modern, mobile-friendly static site.

- **Spanish-first, with full English pages** under `/en/` (Pueblo's Church). Every page has a language switch in the header.
- **No build tools to install:** just Python 3 (already on macOS/Linux; on Windows, install it from python.org)
- **Hosted free on GitHub Pages**, deployed automatically when `main` changes

## Quick start

```bash
git clone <this repo>
cd la-iglesia-del-pueblo-web
python3 tools/build.py              # build into dist/
python3 tools/check.py              # check links, alt text, etc.
python3 -m http.server -d dist 8000 # open http://localhost:8000
```

## Common edits

| I want to… | Edit |
|---|---|
| Change service times, phone, email, address, social links, giving link | `data/site.json` |
| Add a new sermon or worship video | Nothing: new uploads on **@laiglesiadelpueblo81** (Spanish) and **@puebloschurch** (English) are added automatically every 3 hours. To add one by hand, put `{ "id": "YouTubeID", "title": "…", "speaker": "…" }` in `data/media.json` |
| Change a page's text | `src/pages/<page>.html` (Spanish) or `src/pages/en/<page>.html` (English) |
| Add an event | add it to `"events"` in `data/events.json` (copy `"_example"`). Times are Houston time, like `2027-01-23T19:00`. `"audience"`: `es`, `en` or `both`. Past events disappear on their own, and each event gets an "Add to my calendar" file |
| Change the menu or footer | `src/partials/header.html`, `src/partials/footer.html` |
| Change colors or fonts | the `:root` block at the top of `assets/css/styles.css` |
| Add a page | copy an existing file in `src/pages/` (and `src/pages/en/`), change the front matter, pair the two slugs in `data/site.json` → `translations`, then link it from the headers/footers (`header.html`, `header-en.html`, …) |

## Pages

Inicio · Historia · Lo que creemos · Pastores · Credo · Ministerios · Sermones (Spanish sermons, English sermons, worship, videos) · Eventos (upcoming events + weekly times) · Visítanos (times, map, contact) · Oración (prayer requests) · Noticias · 404.
English: Home · History · What We Believe · Pastors · Creed · Ministries · Sermons · Events · Visit · Prayer · News, all under `/en/`.
Old WordPress addresses (`/sobre-nosotros/`, `/calendario/` → Eventos, `/adoracion/`, `/videos/`, `/multimedia-y-eventos/`) redirect to the new pages.

## Automatic YouTube videos

`.github/workflows/update-videos.yml` runs `tools/update_videos.py` every 3 hours. It reads the public feed of each channel in `data/site.json` → `youtube_channels` (no API key), sorts new uploads into **Sermones**, **Sermons in English** or **Adoración** by title, keeps one copy of each sermon (the newest upload), commits `data/media.json` and republishes the site. Run it now from the Actions tab ("Run workflow"), or locally with `python3 tools/update_videos.py --dry-run`. To undo a wrong video, delete its entry from `data/media.json` (or revert the bot's commit).

## Working together

See **[CONTRIBUTING.md](CONTRIBUTING.md)**. In short: make a branch, make your change, run build + check, open a pull request, and get one review.

## AI agents

This repo ships 8 [Claude Code](https://claude.com/claude-code) sub-agents in `.claude/agents/`, so everyone who uses Claude Code on the project gets the same team:

| Agent | Job |
|---|---|
| `frontend-dev` | Builds pages, CSS, JS, build script |
| `code-reviewer` | Reviews diffs/PRs for bugs and conventions |
| `security-auditor` | CSP, XSS, privacy of forms/embeds, secrets, Actions |
| `ui-designer` | Visual design system, layout, responsive look |
| `content-editor` | Spanish/English copy, church facts, adding videos |
| `accessibility-auditor` | WCAG 2.2 AA: contrast, keyboard, screen readers |
| `seo-performance` | Meta/structured data, sitemap, image weight, speed |
| `qa-tester` | End-to-end testing at phone/tablet/desktop sizes |

Example: in Claude Code, *"use the content-editor agent to add this week's sermon: https://youtu.be/…"*

## Content status

Content was copied from the current site on 2026-12-13. Open questions for the church (conflicting service times, missing photo, wording fixes to approve) are listed in **[CONTENT-NOTES.md](CONTENT-NOTES.md)**.
