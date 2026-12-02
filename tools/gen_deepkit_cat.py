#!/usr/bin/env python3
"""Generate the DeepKit Nyx portrait frames (4-bit PROGMEM) + previews.

Design canvas is 48x48; every frame is upscaled 2x with NEAREST so the
on-device result is a chunky 96x96 pixel-art portrait.  Each pixel is a 4-bit
palette index (0 = transparent).  Nyx is a close-up face: big ears, large
pink eyes with highlights, white whiskers, a pink nose and magenta stripes,
matching the reference art.
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = H = 48
SCALE = 2
OUT_W = OUT_H = W * SCALE

T, OUT, DARK, PUR, LITE, LAV, MAG, PINK, LPINK, WHITE, BLACK, GLOW, DEEP, VIOLET, NEAR, GREY = range(16)

PALETTE = [
    (8, 2, 18),       # 0 transparent / background
    (11, 0, 20),      # 1 outline
    (38, 10, 58),     # 2 dark purple shadow
    (92, 24, 150),    # 3 purple fur
    (140, 40, 210),   # 4 light purple fur
    (188, 70, 240),   # 5 lavender highlight
    (200, 0, 130),    # 6 magenta stripe
    (255, 60, 180),   # 7 pink ear / iris / nose
    (255, 150, 220),  # 8 light pink
    (255, 255, 255),  # 9 white whisker / eye
    (0, 0, 0),        # 10 black pupil
    (255, 210, 235),  # 11 pale pink eye
    (60, 9, 108),     # 12 deep purple
    (90, 24, 154),    # 13 violet
    (26, 11, 46),     # 14 near black
    (160, 120, 200),  # 15 grey-lavender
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


def rect(d, p0, p1, fill=PUR, outline=OUT):
    box = (p0[0], p0[1], p1[0], p1[1])
    if outline is None:
        d.rectangle(box, fill=fill)
    else:
        d.rectangle(box, fill=fill, outline=outline, width=1)


def line(d, pts, width=1, fill=PUR):
    d.line(pts, fill=fill, width=width, joint="curve")


def portrait(eye="open", pupil=(0, 0), mouth="closed", tongue=False, bob=0, lean=0):
    img = blank()
    d = ImageDraw.Draw(img)

    def P(pts):
        return [(x + lean, y + bob) for x, y in pts]

    def M(pts):
        return [(W - 1 - x + lean, y + bob) for x, y in pts]

    # Chest/neck first, behind the head.
    poly(d, P([(9, 44), (16, 42), (32, 42), (39, 44), (42, 48), (6, 48)]), LITE)
    line(d, P([(16, 45), (20, 47)]), 1, MAG)
    line(d, P([(32, 45), (28, 47)]), 1, MAG)

    # Ears, behind the head.
    for mirror in (False, True):
        pts = [(10, 17), (4, 1), (21, 8), (23, 20)]
        inner = [(12, 16), (8, 6), (18, 10), (20, 17)]
        s1 = [(13, 14), (11, 9), (15, 11)]
        s2 = [(16, 15), (15, 11), (18, 13)]
        if mirror:
            poly(d, M(pts), PUR)
            poly(d, M(inner), PINK)
            line(d, M(s1), 1, MAG)
            line(d, M(s2), 1, MAG)
        else:
            poly(d, P(pts), PUR)
            poly(d, P(inner), PINK)
            line(d, P(s1), 1, MAG)
            line(d, P(s2), 1, MAG)

    # Head silhouette with jagged cheek tufts.
    ell(d, (6, 9), (42, 46), fill=PUR)
    cheek = [(7, 24), (1, 27), (6, 31), (1, 36), (8, 38), (7, 44), (15, 45),
             (12, 38), (14, 32), (10, 28)]
    poly(d, P(cheek), LITE)
    poly(d, M(cheek), LITE)
    # Re-outline the head over the tufts.
    d.ellipse((6 + lean, 9 + bob, 42 + lean, 46 + bob), outline=OUT, width=1)

    # Forehead highlight.
    ell(d, (13, 11), (35, 31), fill=LITE, outline=None)

    # Magenta forehead M and cheek stripes.
    line(d, P([(17, 12), (20, 18), (24, 13), (28, 18), (31, 12)]), 1, MAG)
    line(d, P([(15, 17), (18, 22), (22, 18), (26, 22), (29, 17)]), 1, MAG)
    line(d, P([(24, 12), (24, 18)]), 1, MAG)
    for pts in ([(7, 31), (12, 33), (10, 37)], [(8, 37), (13, 39), (12, 42)]):
        line(d, P(pts), 1, MAG)
        line(d, M(pts), 1, MAG)

    # Eyes.
    if eye in ("open", "wide"):
        h = 4 if eye == "open" else 5
        left = [(10, 25), (16, 21), (23, 24), (22, 30), (16, 31), (10, 29)]
        right = [(37, 25), (31, 21), (24, 24), (25, 30), (31, 31), (37, 29)]
        poly(d, P(left), LPINK)
        poly(d, M(left), LPINK)
        # Irises (mirror the pupil offset for the right eye).
        for cx, sx in ((17, 1), (30, -1)):
            ix = cx + sx * pupil[0] + lean
            iy = 26 + pupil[1] + bob
            r = 4 if eye == "open" else 5
            ell(d, (ix - r, iy - r), (ix + r, iy + r), fill=PINK)
            rect(d, (ix - 1, iy - 2), (ix, iy + 2), fill=BLACK, outline=None)
            rect(d, (ix - 2, iy - r + 1), (ix - 1, iy - r + 2), fill=WHITE, outline=None)
        # Dark brows above the eyes, thin so the eyes stay open.
        line(d, P([(9, 22), (16, 19), (22, 21)]), 1, OUT)
        line(d, M([(9, 22), (16, 19), (22, 21)]), 1, OUT)
        line(d, P([(11, 21), (16, 19), (21, 20)]), 1, MAG)
        line(d, M([(11, 21), (16, 19), (21, 20)]), 1, MAG)
    elif eye == "squint":
        left = [(10, 25), (16, 23), (23, 25), (22, 29), (16, 30), (10, 28)]
        poly(d, P(left), LPINK)
        poly(d, M(left), LPINK)
        for cx, sx in ((17, 1), (30, -1)):
            ix = cx + sx * pupil[0] + lean
            iy = 27 + pupil[1] + bob
            ell(d, (ix - 3, iy - 2), (ix + 3, iy + 2), fill=PINK)
            rect(d, (ix - 1, iy - 2), (ix, iy + 2), fill=BLACK, outline=None)
            rect(d, (ix - 2, iy - 2), (ix - 1, iy - 1), fill=WHITE, outline=None)
        line(d, P([(9, 22), (16, 20), (22, 22)]), 1, OUT)
        line(d, M([(9, 22), (16, 20), (22, 22)]), 1, OUT)
    else:  # closed
        line(d, P([(10, 26), (16, 29), (23, 26)]), 2, OUT)
        line(d, M([(10, 26), (16, 29), (23, 26)]), 2, OUT)
        line(d, P([(11, 25), (16, 28), (22, 25)]), 1, MAG)
        line(d, M([(11, 25), (16, 28), (22, 25)]), 1, MAG)

    # Nose and mouth.
    poly(d, P([(24, 34), (21, 37), (27, 37)]), PINK)
    line(d, P([(24, 34), (24, 37)]), 1, OUT)
    rect(d, (23, 35), (24, 35), fill=LPINK, outline=None)
    if mouth == "open":
        ell(d, (19, 39), (29, 45), fill=BLACK)
        if tongue:
            ell(d, (21, 42), (27, 45), fill=PINK, outline=None)
        else:
            ell(d, (21, 42), (27, 44), fill=DEEP, outline=None)
    else:
        line(d, P([(24, 37), (24, 40)]), 1, OUT)
        line(d, P([(24, 40), (19, 42)]), 1, OUT)
        line(d, P([(24, 40), (29, 42)]), 1, OUT)

    # White whiskers.
    for pts in ([(12, 35), (1, 32)], [(12, 38), (0, 37)], [(13, 41), (3, 44)]):
        line(d, P(pts), 1, WHITE)
        line(d, M(pts), 1, WHITE)

    return img


def frame_sit():
    return portrait()


def frame_sit2():
    return portrait(bob=1, pupil=(0, 1))


def frame_blink():
    return portrait(eye="closed")


def frame_walk1():
    return portrait(lean=-1, pupil=(-1, 0), eye="squint")


def frame_walk2():
    return portrait(lean=1, pupil=(1, 0), eye="squint")


def frame_play1():
    return portrait(eye="wide", pupil=(2, 1), mouth="open")


def frame_play2():
    return portrait(eye="wide", pupil=(-2, 1), mouth="open")


def frame_play3():
    return portrait(eye="wide", pupil=(0, 2), mouth="open")


def frame_sleep(tall=0):
    return portrait(eye="closed", bob=2 + tall, mouth="closed")


def frame_stretch():
    return portrait(eye="squint", mouth="open", bob=-1)


def frame_yawn():
    return portrait(eye="closed", mouth="open", bob=0)


def frame_groom():
    return portrait(eye="squint", mouth="open", tongue=True)


def frame_chase(phase):
    return portrait(lean=2 if phase == 0 else -2, pupil=(2, 0) if phase == 0 else (-2, 0), eye="squint")


def frame_groom2():
    return portrait(eye="squint", mouth="open", tongue=True, bob=1)


def frame_stretch2():
    return portrait(eye="squint", mouth="open", bob=-1, pupil=(0, -1))


def frame_sleep3():
    return portrait(eye="closed", bob=3, mouth="closed")


FRAMES = {
    "CAT_SIT": frame_sit(),
    "CAT_SIT2": frame_sit2(),
    "CAT_WALK1": frame_walk1(),
    "CAT_WALK2": frame_walk2(),
    "CAT_PLAY1": frame_play1(),
    "CAT_PLAY2": frame_play2(),
    "CAT_PLAY3": frame_play3(),
    "CAT_SLEEP": frame_sleep(0),
    "CAT_SLEEP2": frame_sleep(1),
    "CAT_STRETCH": frame_stretch(),
    "CAT_YAWN": frame_yawn(),
    "CAT_GROOM": frame_groom(),
    "CAT_BLINK": frame_blink(),
    "CAT_CHASE1": frame_chase(0),
    "CAT_CHASE2": frame_chase(1),
    "CAT_GROOM2": frame_groom2(),
    "CAT_STRETCH2": frame_stretch2(),
    "CAT_SLEEP3": frame_sleep3(),
}


def up(img):
    return img.resize((OUT_W, OUT_H), Image.NEAREST)


def to_bits(img):
    img = up(img)
    px = img.load()
    out = []
    for y in range(OUT_H):
        for x in range(0, OUT_W, 2):
            out.append(((px[x, y] & 0x0F) << 4) | (px[x + 1, y] & 0x0F))
    return out


def rgb565(rgb):
    r, g, b = rgb
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def emit_header(path):
    lines = []
    lines.append("// Auto-generated by tools/gen_deepkit_cat.py - do not edit.")
    lines.append("#ifndef __DEEPKIT_CAT_ASSETS_H__")
    lines.append("#define __DEEPKIT_CAT_ASSETS_H__")
    lines.append("")
    lines.append("#include <Arduino.h>")
    lines.append("")
    lines.append(f"#define DEEPKIT_CAT_W {OUT_W}")
    lines.append(f"#define DEEPKIT_CAT_H {OUT_H}")
    lines.append("")
    lines.append("static const uint16_t CAT_PALETTE[16] PROGMEM = {")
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
    cell = OUT_W * 3
    pad = 8
    cols = 5
    rows = 4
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
        big = up(img).convert("RGB").resize((cell, cell), Image.NEAREST)
        sheet.paste(big, (x, y))
        sd.text((x, y + cell + 2), name, font=font, fill=(210, 160, 235))
    sheet.save(os.path.join(outdir, "deepkit_cat_frames.png"))


def main():
    header = os.path.join(ROOT, "src/core/deepkit_cat_assets.h")
    emit_header(header)
    emit_previews(os.path.join(ROOT, "screenshots"))
    print("wrote", header, "and screenshots/deepkit_cat_frames.png")


if __name__ == "__main__":
    main()
