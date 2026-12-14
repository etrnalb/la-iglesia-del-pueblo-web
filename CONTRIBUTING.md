# Contributing

Thanks for helping build the church website! 🙏

## Workflow

1. **Pick or open an issue** so others know what you're working on.
2. **Branch** from `main`: `git switch -c feature/short-description` (or `content/…`, `fix/…`).
3. **Make the change.** Edit `src/`, `data/` or `assets/`, never `dist/`.
4. **Build and check:**
   ```bash
   python3 tools/build.py && python3 tools/check.py
   python3 -m http.server -d dist 8000   # look at it on desktop and phone size
   ```
5. **Commit** with a clear message: `Add Christmas service times`, `Fix menu on iPhone SE`.
6. **Push and open a pull request.** CI runs the same checks. One teammate reviews, then merge.
7. Merging to `main` deploys the site automatically.

## Ground rules

- **Church facts live in `data/site.json`.** Don't type the phone number, times or address into pages.
- **Doctrinal content and the pastors' bios are the church's words.** Fix typos only, and note every change in `CONTENT-NOTES.md` for the pastors to approve.
- **Mobile first.** Check at 360px wide. Nothing should scroll sideways.
- **No inline JavaScript** (the security policy blocks it). Put JS in `assets/js/main.js`.
- **Images:** resize before adding (max ~1600px wide, JPEG quality ~78), and always write `alt` text in Spanish.
- **No secrets** (API keys, passwords) in the repo, ever.
- **Ask before adding** new libraries, trackers/analytics, or third-party embeds.

## Getting access

Ask the repo owner to add your GitHub username as a collaborator (Settings → Collaborators).
