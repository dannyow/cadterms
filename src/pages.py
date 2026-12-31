"""Static HTML, relative offline assets and public discovery metadata."""
from html import escape
import json
from pathlib import Path
import re
from string import Template
from urllib.parse import urlparse
from PIL import Image

from catalog import BASE_URL, NAME, IDS, SECTIONS, LANGUAGES
from geometry import palette
from models import image_id
from fonts import family

SITE = Path("site")
ARROW = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v13m-5-5 5 5 5-5M4 17v4h16v-4"/></svg>'
CHEVRON = '<svg class="chevron" viewBox="0 0 16 16" aria-hidden="true"><path d="m3 6 5 5 5-5"/></svg>'

THEMES = {
    "light": '<circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2m0 15v2M2.5 12h2m15 0h2M5.3 5.3l1.4 1.4m10.6 10.6 1.4 1.4m0-13.4-1.4 1.4M6.7 17.3l-1.4 1.4"/>',
    "dark": '<path d="M20.5 14.2A8.7 8.7 0 0 1 9.8 3.5a8.7 8.7 0 1 0 10.7 10.7Z"/>',
    "system": '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8.5 20.5h7M12 17v3.5"/>',
}


def folder(code):
    return "" if code == "en" else code + "/"


def credit(text):
    html = re.sub(r"\[([^\]]+)\]", r'<a href="https://x.com/a28szk/status/2138452776992776388">\1</a>', text)
    for handle in ("dannyow", "a28szk"):
        html = html.replace("@"+handle, f'<a href="https://x.com/{handle}">@{handle}</a>')
    return html


def page(locales, lang, base):
    data = locales[lang]
    root = "../" if folder(lang) else "./"
    ui = {key: escape(value) for key,value in data["ui"].items()}
    for value in data["ui"].values():
        family(value)
    alternates = [f'<link rel="alternate" hreflang="{code}" href="{base}{folder(code)}">'
                  for code in LANGUAGES]
    alternates.append(f'<link rel="alternate" hreflang="x-default" href="{base}">')
    def flag(ui):
        return f'<img class="flag" width="24" height="17" src="{root}flags/{escape(ui["flag"])}.svg" alt="">'
    name = f'{ui["languages"]}: {ui["language"]}'
    picker = (f'<details class="menu language"><summary aria-label="{name}" title="{name}">'
              f'{flag(data["ui"])}{CHEVRON}</summary><ul>')
    for code, loc in locales.items():
        current = ' aria-current="true"' if code == lang else ""
        picker += (f'<li><a lang="{code}" hreflang="{code}" href="{root}{folder(code)}index.html"{current}>'
                   f'{flag(loc["ui"])}{escape(loc["ui"]["language"])}</a></li>')
    picker += "</ul></details>"
    icons = {key: f'<svg class="{key}" viewBox="0 0 24 24" aria-hidden="true">{shape}</svg>'
             for key, shape in THEMES.items()}
    theme_menu = (f'<details class="menu theme"><summary aria-label="{ui["theme"]}" title="{ui["theme"]}">'
                  f'{"".join(icons.values())}{CHEVRON}</summary><ul>')
    for key, icon in icons.items():
        theme_menu += f'<li><button value="{key}">{icon}{ui[key]}</button></li>'
    theme_menu += "</ul></details>"
    rows, cards, options = [], [], []
    for j, section in enumerate(SECTIONS):
        title = escape(data["sections"][section])
        options.append(f'<option value="{section}">{title}</option>')
        cards.append(f'<section data-section="{section}"><h2><small>{section}</small>{title}</h2><div class="grid">')
        for k in IDS[20*j:20*j+20]:
            item = data["terms"][k]
            rows.append(dict(id=k, section=section, english=locales["en"]["terms"][k]["term"], **item))
            image = root + "img/" + image_id(locales, lang, k)
            dark = f"img/{image_id(locales, lang, k)}-dark.webp"
            source = (f'<source srcset="{root}{dark}" media="(prefers-color-scheme:dark)">'
                      if (SITE/dark).is_file() else "")
            alt = escape(data["labels"].get(k, ""))
            cards.append(f'<a class="card" href="#{k}"><picture>{source}<img width="675" height="384" '
                         f'loading="lazy" decoding="async" src="{image}.webp" alt="{alt}"></picture>'
                         f'<h3><small>{k}</small>{escape(item["term"])}</h3>'
                         f'<p>{escape(item["definition"])}</p></a>')
        cards.append("</div></section>")
    dataset = dict(root=root, rows=rows, colors=palette, ui=data["ui"],
                   sections=data["sections"], labels=data["labels"])
    payload = json.dumps(dataset, ensure_ascii=False, separators=(",",":")).replace("<","\\u003c")
    html = Template(Path("src/page.html").read_text()).substitute(
        **ui, name=NAME, lang=lang, root=root, base=base, canonical=base+folder(lang),
        credit_html=credit(ui["credit"]), alternates="\n".join(alternates),
        picker=picker, theme_menu=theme_menu, cards="\n".join(cards), options="".join(options),
        dataset=payload, arrow=ARROW, chevron=CHEVRON)
    directory = SITE / folder(lang)
    directory.mkdir(exist_ok=True)
    (directory/"index.html").write_text(html, encoding="utf-8")


def publish(locales):
    base = BASE_URL.rstrip("/") + "/"
    for lang in locales:
        page(locales, lang, base)
    urls = "".join(f"<url><loc>{base}{folder(code)}</loc></url>\n" for code in locales)
    (SITE/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+urls+'</urlset>\n')
    (SITE/"robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n")
    (SITE/".nojekyll").touch()
    en = locales["en"]["ui"]
    links = "".join(f'<p lang="{code}"><a href="./{folder(code)}index.html">{escape(loc["ui"]["home"])}</a></p>'
                    for code,loc in locales.items())
    # The host serves the same error document at arbitrary depths. Resolve the
    # published prefix on the current origin without assuming a host name.
    prefix = json.dumps(urlparse(base).path)
    fix_links = f"""<script>
if (location.protocol !== "file:") {{
  const prefix = {prefix}
  const base = new URL(location.pathname.startsWith(prefix) ? prefix : "/", location.origin)
  for (const link of document.links) link.href = new URL(link.getAttribute("href"), base)
}}
</script>"""
    (SITE/"404.html").write_text(f'<!doctype html><html lang="en"><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>404 | {escape(en["missing"])}</title><style>body{{margin:10%;font:18px/1.5 sans-serif;'
        f'color-scheme:light dark}}h1{{font-weight:400}}a{{color:light-dark(#305d99,#2997ff)}}</style>'
        f'<h1>404 · {escape(en["missing"])}</h1>{links}{fix_links}</html>')
    preview = Image.new("RGB",(1200,630),"#fafbfc")
    for x,y,k,w in [(-55,185,"004",440),(810,185,"024",440),(274,130,"127",652)]:
        pic = Image.open(SITE/f"img/{k}.webp").convert("RGBA").resize((w,round(w*384/675)),Image.Resampling.LANCZOS)
        preview.paste(pic,(x,y),pic)
    preview.save(SITE/"preview.png")
