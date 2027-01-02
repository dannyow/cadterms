"""Audit the committed output using only Python's standard library."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
from urllib.parse import urlparse
from xml.etree import ElementTree

from catalog import BASE_URL, FOLLOW_URL, REPO_URL, IDS, SECTIONS, LANGUAGES, load

SITE = Path("site")
OUTSIDE = {REPO_URL, FOLLOW_URL, "https://x.com/dannyow", "https://x.com/a28szk",
           "https://x.com/a28szk/status/2138452776992776388"}


class Audit(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.links = set()
        self.ids = []
        self.alternates = {}
        self.images = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("class") == "card":
            self.ids.append(a["href"][1:])
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a["href"]
            return
        if tag == "link" and a.get("rel") == "alternate":
            self.alternates[a["hreflang"]] = a["href"]
            return
        for key in ("src", "href"):
            if key not in a:
                continue
            url = a[key]
            if url.startswith("#"):
                continue
            if url in OUTSIDE and tag == "a":
                self.links.add(url)
                continue
            assert not urlparse(url).scheme and not url.startswith("/"), (self.path, url)
            asset = (self.path.parent / url).resolve()
            assert asset.is_relative_to(SITE.resolve()) and asset.is_file(), asset
            if tag == "img" and a.get("class") != "flag":
                assert a["loading"] == "lazy"
                self.images.append(asset)


def verify():
    locales = load()
    base = BASE_URL.rstrip("/") + "/"
    urls = {code: base + (code+"/" if code!="en" else "") for code in LANGUAGES}
    sitemap = ElementTree.parse(SITE/"sitemap.xml")
    assert {node.text for node in sitemap.iterfind(".//{*}loc")} == set(urls.values())
    for name in (".nojekyll", "404.html", "preview.png", "robots.txt", "app.js",
                 "viewer.js", *(f"img/{k}-dark.webp" for k in ("045", "154")), "three-LICENSE.txt", "fonts/Inter.woff2", "fonts/NotoSansJP.woff2"):
        assert (SITE/name).is_file(), name
    Audit(SITE/"404.html")
    annotated = [k for k in IDS if not (SITE/f"data/{k}.js").read_text().endswith(",[]]);\n")]
    for lang, data in locales.items():
        path = SITE/("" if lang=="en" else lang)/"index.html"
        html = path.read_text(encoding="utf-8")
        page = Audit(path)
        assert f'<html lang="{lang}">' in html
        assert page.canonical == urls[lang]
        assert page.alternates == {**urls, "x-default":base}
        assert page.links == OUTSIDE
        assert tuple(page.ids) == IDS and len(page.images) == len(IDS)
        assert html.count('-dark.webp" media=') == len(annotated), lang
        payload = json.loads(re.search(r"window.catalog=(.*?)</script>",html).group(1))
        assert payload["ui"] == data["ui"] and payload["sections"] == data["sections"]
        assert payload["labels"] == data["labels"]
        assert len(payload["rows"]) == len(IDS)
        for k,row in zip(IDS,payload["rows"]):
            assert row == dict(data["terms"][k], id=k, section=next(s for s,ids in SECTIONS.items() if k in ids),
                               english=locales["en"]["terms"][k]["term"]), (lang,k)
        for only in ("", *(f"-{s}" for s in SECTIONS)):
            poster = SITE/f"posters/cadterms-{lang}{only}.png"
            assert poster.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", poster
        print(lang, len(IDS), "cards, labels, links, metadata and source data verified")
    assert len(list((SITE/"posters").glob("*.png"))) == len(locales)*(1+len(SECTIONS))
    assert len(list(SITE.rglob("*.stl"))) == len(IDS)
    assert len(list((SITE/"data").glob("*.js"))) == len(IDS)
    for k in IDS:
        raw = (SITE/f"data/{k}.js").read_text()
        prefix = f'window.showPart("{k}",'
        assert raw.startswith(prefix)
        nv,nf,encoded,notes = json.loads(raw[len(prefix):-3])
        assert len(bytes.fromhex(encoded)) == nv*12 + nf*7
        assert any(note[2] for note in notes) == (k in locales["en"]["labels"])
        stl = (SITE/f"stl/{k}.stl").read_bytes()
        assert len(stl) == 84+50*nf and struct.unpack_from("<I",stl,80)[0] == nf
    size = sum(p.stat().st_size for p in SITE.rglob("*") if p.is_file())
    # Allow for a page, annotated pictures and ten posters per language.
    assert size < 42_000_000 + 12_000_000 * len(locales), size
    print(len(IDS), "STL and viewer pairs verified,", size, "site bytes")


if __name__ == "__main__":
    verify()
