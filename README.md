# Site — draft, local only, NOT published

Brand in the files: **SoloStack** (name approved by tafanael on 2026-12-07, see `../names.md`).
If he picks SoloKit or SoloPilot, change the BRAND line in `build.py` and re-run it.

## Preview locally
```bash
cd site
python3 -m http.server 8000
# open http://localhost:8000
```
Or open `index.html` directly in a browser. No build step, no external fonts, no tracking, no JavaScript.

## Rebuild after editing articles
```bash
cd site
python3 build.py
```
This regenerates `index.html` and `articles/*.html` from `../artigos/*.md`.

## What is NOT done (on purpose)
- No domain bought, no hosting created, no GitHub Pages / Blogger account.
- No AdSense, no affiliate accounts, no affiliate links in the articles.
- No Pinterest account, no posts published anywhere.
- Prices are from vendor pages in late 2026 — re-check before publishing.
