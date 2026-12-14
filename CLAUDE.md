# La Iglesia del Pueblo — website

Static, Spanish-first website for La Iglesia del Pueblo (Pasadena, TX), with English pages (Pueblo's Church) under `/en/`. No framework, no npm. Python 3 standard library only.

## Commands
- Build: `python3 tools/build.py` → writes `dist/`
- Check: `python3 tools/check.py` (links, alt text, CSP-safe scripts, one h1, meta) — must pass before commit
- Preview: `python3 -m http.server -d dist 8000` → http://localhost:8000

## Layout
- `src/pages/*.html` – Spanish pages; `src/pages/en/*.html` – English pages (served at `/en/…`). Front matter comment on top (`title`, `description`, `nav`). Every page must be paired in `site.json` → `translations`
- `data/events.json` – special events (past ones are dropped at build and hidden by JS)
- `src/partials/` – header, footer, forms, icons, schema; `name-en.html` replaces `name.html` on English pages; `src/layout.html` – page shell (CSP lives here)
- `data/site.json` – the ONLY place for church facts (times, address, phone, email, links, redirects)
- `data/media.json` – YouTube videos (newest first); `tools/update_videos.py` (scheduled workflow) adds new uploads from both channels
- `assets/css/styles.css` – design tokens in `:root`; `assets/js/main.js` – all JS
- `dist/` is generated — never edit it, never commit it

## Template tokens
`{{ site.phone }}` (escaped value) · `{{ svc.english.time }}` (service by key) · `{{ json:site.name }}` (JSON-LD) · `{{> partial }}` · `{{ media:sermones }}` / `{{ media:sermones:6 }}` / `{{ media:sermones:rest }}` · `{{ featured:sermones }}` · `{{ services }}` / `{{ services:compact }}` (language follows the page) · `{{ events }}` · `{{ svc.english.time_en }}` / `day_en` / `day_label_en`

## Rules
- Mobile first; no horizontal scroll at 360px.
- No inline `<script>` / `on*=` (CSP). New third-party origins must be added to the CSP on purpose.
- Never type service times, phone numbers or addresses into pages or front matter: use tokens.
- Doctrinal text and pastor bios: fix typos only; log changes in `CONTENT-NOTES.md`.
- A change to one language's page usually needs the same change in the other.
- Home page stays short (~3.5 screens); new content gets its own page.
- Branch per change, PR to `main`, one review before merge.

## Agents (`.claude/agents/`)
frontend-dev · code-reviewer · security-auditor · ui-designer · content-editor · accessibility-auditor · seo-performance · qa-tester
