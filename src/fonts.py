"""Make redistributable web fonts, then use those same outlines for print."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import json
import shutil
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import ImageFont
from catalog import load

DEST = Path("site/fonts")
LATIN, JP = "Inter", "NotoSansJP"


def refresh():
    DEST.mkdir(parents=True, exist_ok=True)
    text = json.dumps(load(), ensure_ascii=False)
    for name in (LATIN, JP):
        source = Path("fonts/source")
        face = TTFont(source / f"{name}.ttf")
        chars = set(map(ord, text))
        if name == LATIN:
            chars.update(range(32, 384))
            instantiateVariableFont(face, {"opsz": 14}, inplace=True)
        else:
            chars.update(range(0x3040, 0x3100))
            chars.update(range(0xff61, 0xffa0))
        opts = subset.Options()
        opts.name_IDs += [13, 14, 16, 17]
        sub = subset.Subsetter(options=opts)
        sub.populate(unicodes=chars)
        sub.subset(face)
        # The reserved name in the Japanese OFL is "Source".
        if name == JP:
            for record in face["name"].names:
                if record.nameID in (1, 4, 6, 16, 25) and "source" in record.toUnicode().lower():
                    raise ValueError("Reserved font name in subset")
        face.flavor = "woff2"
        face.save(DEST / f"{name}.woff2")
        shutil.copyfile(source / f"{name}-OFL.txt", DEST / f"{name}-OFL.txt")


@lru_cache(None)
def outlines(name):
    face = TTFont(DEST / f"{name}.woff2")
    face.flavor = None
    data = BytesIO()
    face.save(data)
    return data.getvalue(), set(face.getBestCmap())


def family(text):
    chars = set(map(ord, text))
    for name in (LATIN, JP):
        if chars <= outlines(name)[1]:
            return name
    missing = chars - outlines(LATIN)[1] - outlines(JP)[1]
    raise ValueError(f"Refresh fonts with python src/fonts.py. Missing glyphs {sorted(map(chr, missing))} in {text}")


@lru_cache(120)
def font(size, weight=400, name=LATIN):
    face = ImageFont.truetype(BytesIO(outlines(name)[0]), size, layout_engine=ImageFont.Layout.BASIC)
    face.set_variation_by_axes([weight])
    return face


if __name__ == "__main__":
    refresh()
