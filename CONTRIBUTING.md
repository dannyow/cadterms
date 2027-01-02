# Contributing

See the [README](README.md#build) for how to build the site.

The build reads the committed WOFF2 fonts, compiles the software renderer, verifies all meshes and writes static files to `site/`. It also checks the poster text and the generated pages. The source geometry is in millimetres.

## Edit or add a language

1. Copy `locales/en.json` to `locales/<code>.json`. Translate the UI, section names, drawing labels, terms and definitions. Keep all keys and numbers. In the credit keep both handles and the square brackets around the linked phrase. Use a native language name for `ui.language` and name a drawing from `src/flags/` in `ui.flag`. Add the drawing there if it is new. Write `{count}` where a text gives the number of terms. Each term can have an optional `search` array of synonyms or readings.
2. Add one line such as `"fr",` to `LANGUAGES` in `src/catalog.py`. English stays first. A new locale automatically gets a directory, search, language options, alternate links, a sitemap entry and a poster.
3. Run `python src/build.py`. Fix any missing or unexpected keys, unsupported glyphs or text overflow reported by the build. Inspect the result. Add the generated poster path to `.large-files-allowed` for repository review if it exceeds 1 MiB. Posters show the page address. To add its QR code, store the squares in `src/qr.json` under the full address. Without an entry the poster has the address only.

English supplies fallback values for absent translations. Publication requires all mandatory keys in each locale. Geometry, term numbers and section membership are independent of translation order.

### Refresh fonts

The committed subsets support Latin including Polish and German, Cyrillic for Russian, kana and the Japanese characters in the catalogue. For new characters, put the original variable fonts from [Inter](https://github.com/google/fonts/tree/main/ofl/inter) and [Noto Sans JP](https://github.com/google/fonts/tree/main/ofl/notosansjp) in `fonts/source/` as `Inter.ttf` and `NotoSansJP.ttf`. Keep the full fonts out of git. Run `python src/fonts.py`, then build again. Include the refreshed subsets and their OFL notices in the change. A script outside those fonts' coverage requires an additional font.

## Check

```sh
python src/catalog.py
npm test
python src/check_site.py
tools/hooks/check.sh
```

Check the section sheets and the full poster, small and wide layouts, and model links after changes. Only the full-resolution poster PNGs need the repository size exception. The check workflow validates the locale schema, search, generated site and repository rules.

## Publish

The site is served from [cadterms.com](https://cadterms.com/) by Vercel. `vercel.json` publishes the committed `site/` directory as it is, with no install or build step, so rebuild and commit all of `site/` before a release.

To host a copy elsewhere, set `BASE_URL` in `src/catalog.py` to its public URL, including any project directory, rebuild, and copy the contents of `site/` to a domain root or a subdirectory. Assets and navigation use relative links. Canonical, alternate, preview and sitemap URLs use the configured public address.
