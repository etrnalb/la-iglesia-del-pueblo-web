# La Iglesia del Pueblo — website

Static, Spanish-first website for La Iglesia del Pueblo (Pasadena, TX). No framework, no npm. Python 3 standard library only.

## Commands
- Build: `python3 tools/build.py` → writes `dist/`
- Check: `python3 tools/check.py` (links, alt text, CSP-safe scripts, one h1, meta) — must pass before commit
- Preview: `python3 -m http.server -d dist 8000` → http://localhost:8000

## Layout
- `src/pages/*.html` – one file per page, front matter comment on top (`title`, `description`, `nav`)
- `src/partials/` – header, footer, forms, icons, schema; `src/layout.html` – page shell (CSP lives here)
- `data/site.json` – the ONLY place for church facts (times, address, phone, email, links, redirects)
- `data/media.json` – YouTube videos (newest first); `tools/update_videos.py` (scheduled workflow) adds new uploads from both channels
- `assets/css/styles.css` – design tokens in `:root`; `assets/js/main.js` – all JS
- `dist/` is generated — never edit it, never commit it

## Template tokens
`{{ site.phone }}` (escaped value) · `{{ svc.english.time }}` (service by key) · `{{ json:site.name }}` (JSON-LD) · `{{> partial }}` · `{{ media:sermones }}` / `{{ media:sermones:6 }}` / `{{ media:sermones:rest }}` · `{{ featured:sermones }}` · `{{ services }}` / `{{ services:compact }}`

## Rules
- Mobile first; no horizontal scroll at 360px.
- No inline `<script>` / `on*=` (CSP). New third-party origins must be added to the CSP on purpose.
- Never type service times, phone numbers or addresses into pages or front matter: use tokens.
- Doctrinal text and pastor bios: fix typos only; log changes in `CONTENT-NOTES.md`.
- Home page stays short (~3.5 screens); new content gets its own page.
- Branch per change, PR to `main`, one review before merge.

## Agents (`.claude/agents/`)
frontend-dev · code-reviewer · security-auditor · ui-designer · content-editor · accessibility-auditor · seo-performance · qa-tester
