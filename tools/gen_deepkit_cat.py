#!/usr/bin/env python3
"""DeepKit Nyx: side-view 2D pixel-art cat, 64x64, 6 frames.

The cat faces right; the firmware flips the sprite when it follows the ball
to the left.  Every pixel is a 4-bit palette index (0 = transparent); the
art is made of coloured dots, no anti-aliasing.
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = H = 64

T, OUT, DARK, PUR, LITE, LAV, MAG, PINK, LPINK, WHITE, BLACK, GLOW, DEEP, VIOLET, NEAR, GREY = range(16)
PALETTE = [
    (8, 2, 18), (11, 0, 20), (38, 10, 58), (92, 24, 150),
    (140, 40, 210), (188, 70, 240), (200, 0, 130), (255, 60, 180),
    (255, 150, 220), (255, 255, 255), (0, 0, 0), (255, 210, 235),
    (60, 9, 108), (90, 24, 154), (26, 11, 46), (160, 120, 200),
]


def blank():
    img = Image.new("P", (W, H), T)
    img.putpalette([c for rgb in PALETTE for c in rgb])
    return img


def ell(d, p0, p1, fill=PUR, outline=OUT):
    box = (p0[0], p0[1], p1[0], p1[1])
    if outline is None:
        d.ellipse(box, fill=fill)
    else:
        d.ellipse(box, fill=fill, outline=outline, width=1)


def poly(d, pts, fill=PUR, outline=OUT):
    if outline is None:
        d.polygon(pts, fill=fill)
    else:
        d.polygon(pts, fill=fill, outline=outline)


def line(d, pts, width=1, fill=PUR):
    d.line(pts, fill=fill, width=width, joint="curve")


def thick(d, pts, width=4, fill=PUR, outline=OUT):
    d.line(pts, fill=outline, width=width + 2, joint="curve")
    d.line(pts, fill=fill, width=width, joint="curve")


def head(d, ox=0, oy=0, eye="open", mouth="closed", tongue=False):
    def P(pts):
        return [(x + ox, y + oy) for x, y in pts]

    # Ears.
    for pts, inner in (
        ([(42, 24), (46, 12), (52, 20)], [(44, 22), (47, 15), (50, 20)]),
        ([(50, 24), (56, 12), (58, 22)], [(51, 22), (55, 15), (57, 21)]),
    ):
        poly(d, P(pts), PUR)
        poly(d, P(inner), PINK)

    # Head.
    ell(d, (38 + ox, 20 + oy), (58 + ox, 40 + oy), fill=PUR)
    ell(d, (40 + ox, 22 + oy), (54 + ox, 32 + oy), fill=LITE, outline=None)
    ell(d, (44 + ox, 22 + oy), (52 + ox, 27 + oy), fill=LAV, outline=None)
    d.ellipse((38 + ox, 20 + oy, 58 + ox, 40 + oy), outline=OUT, width=1)

    # Magenta head stripes.
    for pts in ([(42, 22), (45, 26)], [(47, 20), (49, 24)], [(52, 20), (54, 24)]):
        line(d, P(pts), 1, MAG)

    # One side eye.
    if eye == "closed":
        line(d, P([(49, 30), (54, 30)]), 2, OUT)
        line(d, P([(50, 29), (54, 29)]), 1, MAG)
    else:
        ell(d, (49 + ox, 27 + oy), (55 + ox, 33 + oy), fill=LPINK)
        ell(d, (51 + ox, 28 + oy), (54 + ox, 32 + oy), fill=PINK, outline=None)
        d.rectangle((52 + ox, 29 + oy, 53 + ox, 31 + oy), fill=BLACK)
        d.rectangle((51 + ox, 28 + oy, 52 + ox, 29 + oy), fill=WHITE)
        line(d, P([(48, 26), (54, 26)]), 1, OUT)
        line(d, P([(48, 27), (53, 27)]), 1, MAG)

    # Nose and mouth.
    poly(d, P([(56, 32), (53, 35), (59, 35)]), PINK, None)
    line(d, P([(56, 32), (56, 35)]), 1, OUT)
    if mouth == "open":
        ell(d, (54 + ox, 36 + oy), (60 + ox, 41 + oy), fill=BLACK)
        if tongue:
            ell(d, (55 + ox, 38 + oy), (59 + ox, 41 + oy), fill=PINK, outline=None)
        else:
            ell(d, (55 + ox, 38 + oy), (59 + ox, 40 + oy), fill=DEEP, outline=None)
    else:
        line(d, P([(56, 35), (56, 37)]), 1, OUT)
        line(d, P([(56, 37), (53, 39)]), 1, OUT)
        line(d, P([(56, 37), (59, 39)]), 1, OUT)

    # Whiskers.
    for pts in ([(58, 34), (63, 32)], [(58, 36), (63, 36)], [(58, 38), (62, 41)]):
        line(d, P(pts), 1, WHITE)


def tail(d, ox=0, oy=0, sway=0, wrap=False):
    if wrap:
        pts = [(14 + ox, 52 + oy), (6 + ox, 48 + oy), (6 + ox, 40 + oy), (12 + ox, 36 + oy)]
    else:
        pts = [(14 + ox + sway * 2, 38 + oy), (7 + ox + sway * 2, 32 + oy),
               (4 + ox + sway * 2, 22 + oy), (8 + ox + sway * 2, 16 + oy)]
    thick(d, pts, 4, LITE)
    line(d, pts, 1, LAV)
    tip = (pts[-1][0] - 2, pts[-1][1] - 2)
    ell(d, (tip[0], tip[1]), (tip[0] + 6, tip[1] + 6), fill=MAG)


def paw(d, x, y, ox=0, oy=0):
    ell(d, (x + ox, y + oy), (x + 6 + ox, y + 4 + oy), fill=LPINK)
    line(d, [(x + 2 + ox, y + 2 + oy), (x + 2 + ox, y + 4 + oy)], 1, OUT)
    line(d, [(x + 4 + ox, y + 2 + oy), (x + 4 + ox, y + 4 + oy)], 1, OUT)


def body_sit(d, ox=0, oy=0, leg=0, sway=0):
    tail(d, ox, oy, sway)
    ell(d, (14 + ox, 32 + oy), (46 + ox, 50 + oy), fill=PUR)
    ell(d, (18 + ox, 38 + oy), (42 + ox, 50 + oy), fill=LITE, outline=None)
    ell(d, (40 + ox, 32 + oy), (46 + ox, 42 + oy), fill=LPINK, outline=None)
    ell(d, (14 + ox, 40 + oy), (28 + ox, 52 + oy), fill=LITE)
    d.ellipse((14 + ox, 32 + oy, 46 + ox, 50 + oy), outline=OUT, width=1)
    for pts in ([(16, 36), (22, 38)], [(30, 34), (34, 36)], [(24, 42), (28, 44)]):
        line(d, [(x + ox, y + oy) for x, y in pts], 1, MAG)
    # Back leg and two front legs.
    bx = 22 if leg == 0 else 26
    thick(d, [(bx + ox, 50 + oy), (bx + ox, 61 + oy)], 4, PUR)
    paw(d, bx - 2, 59, ox, oy)
    thick(d, [(38 + ox, 50 + oy), (38 + ox, 61 + oy)], 4, PUR)
    paw(d, 36, 59, ox, oy)
    thick(d, [(44 + ox, 50 + oy), (44 + ox, 61 + oy)], 4, PUR)
    paw(d, 42, 59, ox, oy)


def body_walk(d, ox=0, oy=0, leg=0, sway=0):
    tail(d, ox, oy, sway)
    ell(d, (14 + ox, 34 + oy), (46 + ox, 50 + oy), fill=PUR)
    ell(d, (18 + ox, 40 + oy), (42 + ox, 50 + oy), fill=LITE, outline=None)
    ell(d, (40 + ox, 34 + oy), (46 + ox, 42 + oy), fill=LPINK, outline=None)
    ell(d, (14 + ox, 40 + oy), (26 + ox, 52 + oy), fill=LITE)
    d.ellipse((14 + ox, 34 + oy, 46 + ox, 50 + oy), outline=OUT, width=1)
    for pts in ([(16, 38), (22, 40)], [(30, 36), (34, 38)]):
        line(d, [(x + ox, y + oy) for x, y in pts], 1, MAG)
    # Four legs: two back, two front; alternate the diagonal pairs.
    a = 2 if leg == 0 else -2
    for x, dx in ((16, a), (26, -a), (36, -a), (46, a)):
        thick(d, [(x + ox, 50 + oy), (x + dx + ox, 61 + oy)], 3, PUR)
        paw(d, x + dx - 2, 59, ox, oy)


def body_sleep(d, breath=0, oy=0):
    oy = oy + breath
    tail(d, 0, oy, wrap=True)
    ell(d, (10, 40 + oy), (50, 60 + oy), fill=PUR)
    ell(d, (16, 48 + oy), (44, 60 + oy), fill=LITE, outline=None)
    ell(d, (12, 42 + oy), (24, 56 + oy), fill=LITE)
    d.ellipse((10, 40 + oy, 50, 60 + oy), outline=OUT, width=1)
    for pts in ([(16, 46 + oy), (20, 48 + oy)], [(42, 46 + oy), (38, 48 + oy)]):
        line(d, pts, 1, MAG)
    paw(d, 16, 56, 0, oy)
    paw(d, 40, 56, 0, oy)


def side_cat(pose="sit", eye="open", mouth="closed", tongue=False, leg=0, sway=0, breath=0):
    img = blank()
    d = ImageDraw.Draw(img)
    if pose == "sleep":
        body_sleep(d, breath)
        head(d, 0, 14 + breath, "closed", mouth, tongue)
    elif pose == "walk":
        body_walk(d, 0, 0, leg, sway)
        head(d, 0, 0, eye, mouth, tongue)
    else:
        body_sit(d, 0, 0, leg, sway)
        head(d, 0, 0, eye, mouth, tongue)
        if pose == "play":
            thick(d, [(42, 48), (48, 40)], 4, PUR)
            paw(d, 46, 34)
    return img


FRAMES = {
    "CAT_SIT": side_cat("sit"),
    "CAT_WALK1": side_cat("walk", leg=0, sway=-1),
    "CAT_WALK2": side_cat("walk", leg=1, sway=1),
    "CAT_SLEEP": side_cat("sleep", eye="closed"),
    "CAT_PLAY": side_cat("play", eye="wide", mouth="open"),
    "CAT_BLINK": side_cat("sit", eye="closed"),
}


def to_bits(img):
    px = img.load()
    out = []
    for y in range(H):
        for x in range(0, W, 2):
            out.append(((px[x, y] & 0x0F) << 4) | (px[x + 1, y] & 0x0F))
    return out


def rgb565(rgb):
    r, g, b = rgb
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def emit_header(path):
    lines = [
        "// Auto-generated by tools/gen_deepkit_cat.py - do not edit.",
        "#ifndef __DEEPKIT_CAT_ASSETS_H__",
        "#define __DEEPKIT_CAT_ASSETS_H__",
        "",
        "#include <Arduino.h>",
        "",
        f"#define DEEPKIT_CAT_W {W}",
        f"#define DEEPKIT_CAT_H {H}",
        "",
        "static const uint16_t CAT_PALETTE[16] PROGMEM = {",
    ]
    for i in range(0, 16, 8):
        lines.append("    " + ", ".join("0x%04X" % rgb565(PALETTE[j]) for j in range(i, i + 8)) + ",")
    lines.append("};")
    lines.append("")
    for name, img in FRAMES.items():
        bits = to_bits(img)
        lines.append(f"static const uint8_t {name}[{len(bits)}] PROGMEM = {{")
        for i in range(0, len(bits), 16):
            lines.append("    " + ", ".join("0x%02X" % b for b in bits[i : i + 16]) + ",")
        lines.append("};")
        lines.append("")
    lines.append("#endif // __DEEPKIT_CAT_ASSETS_H__")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def emit_previews(outdir):
    os.makedirs(outdir, exist_ok=True)
    cell = W * 4
    pad = 8
    cols = 3
    rows = 2
    bg = PALETTE[0]
    sheet = Image.new("RGB", (cols * (cell + pad) + pad, rows * (cell + pad + 14) + pad), bg)
    from PIL import ImageDraw as ID, ImageFont
    sd = ID.Draw(sheet)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 10)
    for i, (name, img) in enumerate(FRAMES.items()):
        c = i % cols
        r = i // cols
        x = pad + c * (cell + pad)
        y = pad + r * (cell + pad + 14)
        big = img.convert("RGB").resize((cell, cell), Image.NEAREST)
        sheet.paste(big, (x, y))
        sd.text((x, y + cell + 2), name, font=font, fill=(210, 160, 235))
    sheet.save(os.path.join(outdir, "deepkit_cat.png"))


def main():
    header = os.path.join(ROOT, "src/core/deepkit_cat_assets.h")
    emit_header(header)
    emit_previews(os.path.join(ROOT, "screenshots"))
    print("wrote", header, "and screenshots/deepkit_cat.png")


if __name__ == "__main__":
    main()
