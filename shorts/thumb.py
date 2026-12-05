#!/usr/bin/env python3
"""Build the 1280x720 thumbnail for a Dyatlov short part.

Layout matches part 2: blurred/darkened fill from the same photo, sharp portrait
feathered into the fill bleeding off the right edge, dark gradient on the left,
brand + 3 headline lines + red rule + sub-line on the left.

usage: thumb.py [part ...]   (default: 3 4 5)
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ART = "/home/Alucard/Projects/dyatlov-render/00-setup/engine/public/dyatlov-pass"
BASE = os.path.dirname(os.path.abspath(__file__))
W, H = 1280, 720

PARTS = {
    3: ("24_footprints_v2.jpg", ["NO BOOTS.", "NO COATS.", "-25°C."], "THE ESCAPE  ·  PART 3"),
    4: ("23_treeline_v2.jpg", ["FOUR WERE STILL", "MISSING - UNTIL", "THE SNOW MELTED."], "THE RAVINE  ·  PART 4"),
    5: ("25_slab_v2.jpg", ["NOT A MONSTER.", "NOT A WEAPON.", "JUST SNOW."], "WHAT REALLY HAPPENED  ·  PART 5"),
}

CREAM = (239, 230, 210)
RED = (196, 42, 46)
BLACK = (10, 9, 8)


def build(part):
    src_name, lines, sub = PARTS[part]
    src = Image.open(os.path.join(ART, src_name)).convert("RGB")

    bg = src.copy()
    sc = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * sc) + 1, int(bg.height * sc) + 1))
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2,
                  (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
    bg = bg.filter(ImageFilter.GaussianBlur(22))
    bg = Image.eval(bg, lambda v: int(v * 0.62))
    gray = bg.convert("L")
    bg = Image.blend(Image.merge("RGB", (gray, gray, gray)), bg, 0.45)

    ph = 820
    pw = int(src.width * ph / src.height)
    fg = src.resize((pw, ph))
    mask = Image.new("L", (pw, ph), 255)
    md = ImageDraw.Draw(mask)
    FEATHER = 90
    for i in range(FEATHER):
        md.line([(i, 0), (i, ph)], fill=int(255 * (i / FEATHER) ** 0.9))
    base = bg.copy()
    base.paste(fg, (W - pw + 34, (H - ph) // 2 + 6), mask)

    grad = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(grad)
    for i in range(W):
        gd.line([(i, 0), (i, H)], fill=int(238 * max(0.0, 1 - i / (W * 0.82)) ** 1.15))
    base = Image.composite(Image.new("RGB", (W, H), (8, 7, 6)), base, grad)

    d = ImageDraw.Draw(base)
    brand = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSansMono-BoldOblique.ttf", 30)
    big = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf", 64)
    small = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf", 26)

    d.text((64, 54), "DYATLOV PASS  ·  1959", font=brand, fill=RED, stroke_width=3, stroke_fill=BLACK)
    for k, line in enumerate(lines):
        d.text((58, 150 + k * 96), line, font=big, fill=CREAM, stroke_width=4, stroke_fill=BLACK)
    d.line([(64, 470), (520, 470)], fill=RED, width=6)
    d.text((64, 500), sub, font=small, fill=(214, 204, 182), stroke_width=3, stroke_fill=BLACK)

    out = os.path.join(BASE, "part%d_thumb.jpg" % part)
    base.save(out, quality=90)
    print("wrote", out, base.size)


if __name__ == "__main__":
    parts = [int(a) for a in sys.argv[1:]] or [3, 4, 5]
    for p in parts:
        build(p)
