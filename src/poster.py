"""Print layout. Text and illustrations occupy disjoint, checked rectangles."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
from catalog import BASE_URL, NAME, SECTIONS, IDS
from fonts import family, font, JP
from geometry import palette
from models import image_id
from pages import folder

WIDTH = 6792  # full poster, as tall as its sections need
ROW = 516
SHEET = 2480, 3508  # A4 upright at 300 dpi, one section
HEAD = 430  # depth of the full poster's title row
# One code for each page address, as rows of dark and light squares.
CODES = json.loads(Path("src/qr.json").read_text())
INK, MUTED, BLUE = "#20242a", "#515966", "#375f99"


def wrap(text, face, width, japanese):
    lines = []
    rest = text
    while rest:
        if face.getlength(rest) <= width:
            lines.append(rest)
            break
        # Prefer word boundaries. Japanese can break before a non-punctuation glyph.
        end = next((i for i in range(1, len(rest)+1) if face.getlength(rest[:i]) > width), len(rest)+1)-1
        if japanese:
            if len(rest)-end<5 and end>8:
                end=len(rest)-5
            while end and rest[end] in "、。）」ッャュョー":
                end -= 1
        else:
            end = rest.rfind(" ", 0, end+1)
        if end <= 0:
            return []
        lines.append(rest[:end])
        rest = rest[end:].lstrip()
    return lines


def save(page, path):
    # 256 colours halve the file. Pick them on a small copy, which takes a fraction of the time.
    sample = page.resize((page.width//6, page.height//6), Image.Resampling.BOX)
    palette = sample.quantize(255, method=Image.Quantize.MEDIANCUT, kmeans=1)
    colors = palette.getpalette()[:255*3]
    palette.putpalette(colors + [255,255,255])
    small = page.quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG)
    # The colour lookup is approximate, so set the paper to exact white by hand.
    pixels = np.array(small)
    pixels[(np.asarray(page) == 255).all(axis=2)] = 255
    out = Image.fromarray(pixels, "P")
    out.putpalette(small.getpalette())
    out.save(path, compress_level=9)


def poster(locales, lang, only=None, measure_only=False):
    # Three sections side by side in each band. A band is as deep as its longest section.
    numbers = list(SECTIONS)
    depth = [max(-(-len(SECTIONS[s])//4) for s in numbers[b:b+3]) for b in range(0, len(numbers), 3)]
    tops = [HEAD+sum(210+ROW*d for d in depth[:b]) for b in range(len(depth))]
    foot = HEAD+sum(210+ROW*d for d in depth)+35
    W, H = SHEET if only else (WIDTH, foot+135)
    data = locales[lang]
    ui = data["ui"]
    page = Image.new("RGB", (1, 1) if measure_only else (W, H), "white")
    draw = ImageDraw.Draw(page)
    minimum = {"term": 99, "definition": 99}
    context = lang

    def label(text, x, y, width, height, size, weight=400, color=INK,
              lines=1, floor=None, role=None):
        name = family(text)
        for px in range(size, (floor or size)-1, -1):
            face = font(px, weight, name)
            rows = wrap(text, face, width-6, name == JP)
            if not rows or len(rows) > lines:
                continue
            boxes = [draw.textbbox((0,0), line, font=face) for line in rows]
            step = int(px*1.27)
            if all(r-l <= width and b-t <= min(step,height) for l,t,r,b in boxes) and (len(rows)==1 or step*len(rows) <= height):
                break
        else:
            raise ValueError(f"{context} poster text does not fit ({width} x {height}): {text}")
        if role:
            minimum[role] = min(px, minimum[role])
        # Centre on one fixed sample, so accents and descenders never move the baseline.
        ref = draw.textbbox((0,0), "あ" if name == JP else "Żg", font=face)
        for n, line in enumerate(rows):
            l,t,r,b = boxes[n]
            top = y+n*step
            baseline = top + min(step,height)//2
            origin = (x-l, baseline - (ref[1]+ref[3])//2)
            bounds = draw.textbbox(origin, line, font=face)
            if not (0 <= x <= bounds[0] and bounds[2] <= x+width <= W and
                    0 <= top <= bounds[1] and bounds[3] <= min(top+step,y+height) <= H):
                raise ValueError(f"{context} poster overflow {line} {bounds}")
            draw.text(origin, line, font=face, fill=color)
        return len(rows)

    def legend(x, y, step, clash):
        for n, (index, key) in enumerate([(1, "feature"), (4, "clash")][:1+clash]):
            draw.ellipse((x+n*step,y,x+n*step+48,y+48), fill=palette[index])
            label(ui[key], x+n*step+76, y-9, step-114, 70, 47, floor=36)

    def address(right, y, size, width, height, px):
        """Page address with its code to the right. Returns the left edge."""
        url = BASE_URL+folder(lang)
        text = url.split("//")[1].rstrip("/")
        if url in CODES:
            code = np.array([[c == "1" for c in row] for row in CODES[url]])
            dots = size//len(code)
            image = Image.fromarray(np.kron(~code, np.ones((dots,dots), bool)))
            right -= image.width
            page.paste(INK, (right,y), Image.fromarray(~np.array(image)))
            right -= height//2
        left = right-int(draw.textlength(text, font=font(px, 520, family(text))))-8
        assert right-left <= width, text
        label(text, left, y+(size-height)//2 if not only else y, right-left, height, px, 520)
        return left

    def entry(k, left, top, s):
        nonlocal context
        context = f"{lang} {k}"
        item = data["terms"][k]
        z = lambda v: round(v*s)
        if not measure_only:
            path = Path("site/img", image_id(locales, lang, k)+".webp")
            pic = Image.open(path).convert("RGBA").resize((z(492),z(280)), Image.Resampling.LANCZOS)
            page.paste(pic, (left+z(6),top), pic)
        label(k, left, top+z(277), z(78), z(48), z(31), 430, MUTED)
        count = label(item["term"], left+z(82), top+z(271), z(428), z(90), z(40), 550,
                      lines=2, floor=z(27), role="term")
        label(item["definition"], left, top+z(375 if count == 2 else 334), z(510), z(131), z(34), 400, MUTED,
              lines=3, floor=z(26), role="definition")

    if only:
        label(NAME, 104, 90, 390, 82, 62, 520)
        left = address(W-104, 90, 210, 700, 82, 50)
        label(ui["title"], 480, 90, left-520, 82, 62, 380, BLUE)
        label(only, 104, 215, 96, 96, 62, 450, BLUE)
        label(data["sections"][only], 214, 192, 1900, 111, 87, 500, floor=60)
        draw.line((104,318,W-104,318), "#d8dfe6", 3)
        rows = -(-len(SECTIONS[only])//4)
        pitch = min(592, 2960//rows)
        for i,k in enumerate(SECTIONS[only]):
            entry(k, 104+(i%4)*579, 362+(i//4)*pitch, min(1.048, pitch/ROW))
        legend(104, 3334, 940, only == "08")
        label(ui["credit"].replace("[","").replace("]",""), 104, 3400, W-208, 44, 27, 400, MUTED, floor=20)
        if not measure_only:
            save(page, f"site/posters/cadterms-{lang}-{only}.png")
        return

    label(NAME, 100, 136, 760, 158, 123, 520)
    left = address(W-96, 50, 360, 1100, 130, 92)-1960
    label(ui["title"], 860, 136, left-920, 158, 122, 380, BLUE)
    legend(left, 189, 940, True)
    for j, section in enumerate(numbers):
        x, y = 96+j%3*2232, tops[j//3]
        context = f"{lang} section {section}"
        label(section, x, y+14, 88, 64, 46, 450, BLUE)
        label(data["sections"][section], x+110, y, 2010, 96, 72, 500, floor=54)
        draw.line((x,y+118,x+2136,y+118), "#d8dfe6", 3)
        for i,k in enumerate(SECTIONS[section]):
            entry(k, x+(i%4)*540, y+144+(i//4)*ROW, 1)
    label(ui["credit"].replace("[","").replace("]",""), 96, foot, W-192, 78, 43, 400, MUTED, floor=34)
    if not measure_only:
        save(page, f"site/posters/cadterms-{lang}.png")
    print(lang, len(IDS), "poster entries checked. Minimum type (px)", minimum, flush=True)


if __name__ == "__main__":
    from catalog import load
    data = load()
    for lang in data:
        for only in (None, *SECTIONS):
            poster(data, lang, only, True)
