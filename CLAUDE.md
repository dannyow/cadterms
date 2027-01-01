# CADTerms

164 mechanical design terms as pictures and 3D models, in four languages

## Layout

- `locales/` holds all reader text. Keep the three-digit IDs stable. `src/sections.json` lists the terms of each section in display order. To add a term, take the next free number, list it there, draw it in `src/geometry.py` and describe it in every locale. English text uses British spelling, with American spellings in `search`.
- `src/catalog.py` defines the locale list, public URL and schema. Validate required keys before applying English fallback.
- `src/geometry.py` defines the solids and annotations. `src/models.py` creates the shared data and STL files. `src/render.py` and `src/raster.cpp` render the WebP illustrations used by the pages and posters.
- `src/pages.py`, `src/page.html` and `src/style.css` produce the static pages. `src/app.js` handles navigation, `src/search.mjs` search and `src/viewer.js` the optional WebGL viewer.
- `src/preview.py` draws the link preview, the letters CAD built from parts.
- `src/poster.py` measures every text line and creates one full poster and eight A4 section sheets per language, as 256-colour PNGs. Each shows its page address and a QR code stored in `src/qr.json`. Only the full posters may exceed 1 MB. Keep the pictures and definitions clear at small sizes.
- `site/` is the published output. Include the entire folder in review. Its WOFF2 fonts are also build inputs. Regenerate them with `src/fonts.py` as described in `CONTRIBUTING.md`.
- `tests/` covers lookup behaviour. The workflow checks the repository. Vercel serves the committed site, as set in `vercel.json`.

## Build and run

Use Python 3.12 in a virtual environment, Node 24, npm and a C++17 compiler. From the project root run `pip install -r requirements.txt`, `npm ci`, then `python src/build.py`. Open `site/index.html` directly. No server is required.

Run `python src/catalog.py`, `npm test`, `python src/check_site.py` and `tools/hooks/check.sh`. Include untracked files explicitly in local hook checks. Verify all four languages at phone and desktop sizes and review the posters one section at a time. Make changes in source and rebuild. Keep assets relative and maintain offline use. The single public address setting is `BASE_URL` in `src/catalog.py`.

## Working in this repo

- Test your own change (build, run, whatever you can observe) before asking a person to try it.
- English for code, commits and docs.
- Commit straight to `main` unless asked otherwise. Install the hooks once per clone:
  `tools/hooks/install.sh`.
- The history is meant to be publishable as it is. The hooks refuse private words in files
  and commit messages (lists outside the repo: `~/.config/lab-private-words` and
  `.git/info/private-words`), secrets, files over 1 MB and content without a licence.
  Raw photos and videos stay outside the repo; only cropped, metadata-free versions go in.
  No session links in commit messages.
- This project stands on its own: no names, paths or links of other private projects in
  tracked files.
- Third-party code and content are listed in `THIRD_PARTY.md`.
