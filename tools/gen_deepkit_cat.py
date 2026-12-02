#!/usr/bin/env python3
"""Generate the DeepKit colour cat frames (4-bit PROGMEM) + previews.

Design canvas is 32x32; every frame is upscaled 2x with NEAREST so the
on-device result is a chunky 64x64 pixel-art sprite.  Each pixel is a 4-bit
palette index (0 = transparent).  The palette is purple/pink, matching the
reference art.
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = H = 32
SCALE = 2
OUT_W = OUT_H = W * SCALE

T, OUT, DARK, PUR, LITE, LAV, MAG, PINK, LPINK, WHITE, BLACK, GLOW, DEEP, VIOLET, NEAR, GREY = range(16)

PALETTE = [
    (8, 2, 18),       # 0 transparent / background
    (11, 0, 20),      # 1 outline
    (42, 10, 61),     # 2 dark purple
    (75, 26, 107),    # 3 purple
    (123, 44, 191),   # 4 light purple
    (157, 78, 221),   # 5 lavender
    (224, 64, 251),   # 6 magenta
    (255, 79, 163),   # 7 pink
    (255, 128, 171),  # 8 light pink
    (255, 255, 255),  # 9 white
    (0, 0, 0),        # 10 black
    (255, 209, 232),  # 11 pale pink
    (60, 9, 108),     # 12 deep purple
    (90, 24, 154),    # 13 violet
    (26, 11, 46),     # 14 near black
    (107, 74, 138),   # 15 grey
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


def line(d, pts, width=2, fill=PUR):
    d.line(pts, fill=fill, width=width, joint="curve")


def clear(d, p0, p1):
    d.rectangle((p0[0], p0[1], p1[0], p1[1]), fill=T)


def eye(d, cx, cy, mode="open"):
    if mode == "open":
        ell(d, (cx - 2, cy - 1), (cx + 2, cy + 1), fill=PINK, outline=OUT)
        d.ellipse((cx - 1, cy - 1, cx + 1, cy), fill=LPINK)
        line(d, [(cx, cy - 1), (cx, cy + 1)], 1, BLACK)
        d.point((cx - 1, cy - 1), fill=WHITE)
    elif mode == "closed":
        line(d, [(cx - 2, cy), (cx + 2, cy)], 1, PINK)
        d.point((cx - 2, cy - 1), fill=MAG)
    elif mode == "happy":
        line(d, [(cx - 2, cy + 1), (cx, cy - 1), (cx + 2, cy + 1)], 1, PINK)
    else:  # sleep
        line(d, [(cx - 2, cy), (cx + 2, cy)], 1, LPINK)


def tail(d, bs, mode):
    if mode == "down":
        line(d, [(18 + bs, 25), (24 + bs, 28), (28 + bs, 30)], 2, PUR)
        rect(d, (27 + bs, 29), (29 + bs, 31), fill=MAG, outline=OUT)
    elif mode == "up":
        line(d, [(18 + bs, 24), (25 + bs, 20), (28 + bs, 22)], 2, PUR)
        rect(d, (27 + bs, 21), (29 + bs, 23), fill=MAG, outline=OUT)
    elif mode == "curl":
        line(d, [(18 + bs, 26), (25 + bs, 30), (29 + bs, 27)], 2, PUR)
        rect(d, (28 + bs, 26), (30 + bs, 28), fill=MAG, outline=OUT)


def base_cat(d, body_shift=0, leg_phase=0, tail_mode="down", eyes="open"):
    bs = body_shift
    tail(d, bs, tail_mode)

    # body + haunches
    ell(d, (4 + bs, 12), (18 + bs, 29), fill=PUR, outline=OUT)
    ell(d, (2 + bs, 24), (20 + bs, 31), fill=PUR, outline=OUT)
    ell(d, (9 + bs, 19), (15 + bs, 27), fill=LITE, outline=None)

    # head
    ell(d, (3 + bs, 2), (17 + bs, 16), fill=PUR, outline=OUT)
    poly(d, [(4 + bs, 5), (5 + bs, 0), (9 + bs, 4)], fill=PUR, outline=OUT)
    poly(d, [(15 + bs, 5), (16 + bs, 0), (12 + bs, 4)], fill=PUR, outline=OUT)
    poly(d, [(5 + bs, 5), (6 + bs, 2), (8 + bs, 5)], fill=PINK, outline=None)
    poly(d, [(14 + bs, 5), (15 + bs, 2), (12 + bs, 5)], fill=PINK, outline=None)

    # legs
    if leg_phase == 0:
        rect(d, (5 + bs, 24), (8 + bs, 31), fill=PUR, outline=OUT)
        rect(d, (13 + bs, 24), (16 + bs, 31), fill=PUR, outline=OUT)
    else:
        rect(d, (4 + bs, 24), (7 + bs, 31), fill=PUR, outline=OUT)
        rect(d, (14 + bs, 24), (17 + bs, 31), fill=PUR, outline=OUT)
    clear(d, (9 + bs, 26), (12 + bs, 31))
    rect(d, (5 + bs, 29), (8 + bs, 31), fill=LITE, outline=OUT)
    rect(d, (13 + bs, 29), (16 + bs, 31), fill=LITE, outline=OUT)

    # forehead + cheek stripes
    line(d, [(8 + bs, 4), (9 + bs, 9)], 1, DARK)
    line(d, [(12 + bs, 3), (12 + bs, 8)], 1, MAG)
    line(d, [(15 + bs, 4), (14 + bs, 9)], 1, DARK)
    line(d, [(4 + bs, 10), (6 + bs, 12)], 1, MAG)
    line(d, [(16 + bs, 10), (14 + bs, 12)], 1, MAG)

    # face
    eye(d, 7 + bs, 9, eyes)
    eye(d, 13 + bs, 9, eyes)
    poly(d, [(10 + bs, 12), (12 + bs, 12), (11 + bs, 13)], fill=PINK, outline=OUT)
    line(d, [(11 + bs, 14), (11 + bs, 15)], 1, OUT)
    line(d, [(9 + bs, 15), (11 + bs, 15)], 1, OUT)
    line(d, [(11 + bs, 15), (13 + bs, 15)], 1, OUT)

    # whiskers
    line(d, [(7 + bs, 13), (1 + bs, 11)], 1, WHITE)
    line(d, [(7 + bs, 14), (0 + bs, 14)], 1, WHITE)
    line(d, [(7 + bs, 15), (1 + bs, 17)], 1, WHITE)
    line(d, [(15 + bs, 13), (21 + bs, 11)], 1, WHITE)
    line(d, [(15 + bs, 14), (22 + bs, 14)], 1, WHITE)
    line(d, [(15 + bs, 15), (21 + bs, 17)], 1, WHITE)


def frame_sit():
    img = blank(); d = ImageDraw.Draw(img)
    base_cat(d, 0, 0, "down", "open")
    return img


def frame_sit2():
    img = blank(); d = ImageDraw.Draw(img)
    base_cat(d, 0, 1, "curl", "open")
    return img


def frame_walk1():
    img = blank(); d = ImageDraw.Draw(img)
    base_cat(d, 1, 0, "up", "open")
    return img


def frame_walk2():
    img = blank(); d = ImageDraw.Draw(img)
    base_cat(d, 0, 1, "down", "open")
    return img


def frame_play1():
    img = blank(); d = ImageDraw.Draw(img)
    base_cat(d, 1, 0, "up", "happy")
    line(d, [(10, 19), (5, 13), (3, 10)], 2, PUR)
    rect(d, (1, 8), (3, 10), fill=LITE, outline=OUT)
    return img


def frame_play2():
    img = blank(); d = ImageDraw.Draw(img)
    base_cat(d, 0, 0, "up", "happy")
    line(d, [(10, 19), (7, 16), (5, 16)], 2, PUR)
    rect(d, (3, 15), (5, 17), fill=LITE, outline=OUT)
    return img


def frame_play3():
    img = blank(); d = ImageDraw.Draw(img)
    base_cat(d, -1, 1, "curl", "happy")
    line(d, [(10, 19), (16, 14), (19, 12)], 2, PUR)
    rect(d, (18, 10), (20, 12), fill=LITE, outline=OUT)
    return img


def frame_sleep(tall=0):
    img = blank(); d = ImageDraw.Draw(img); t = tall
    ell(d, (2, 16 - t), (30, 31), fill=PUR, outline=OUT)
    ell(d, (5, 11 - t), (19, 23), fill=PUR, outline=OUT)
    poly(d, [(6, 14 - t), (6, 9 - t), (10, 12 - t)], fill=PUR, outline=OUT)
    poly(d, [(18, 14 - t), (18, 9 - t), (14, 12 - t)], fill=PUR, outline=OUT)
    poly(d, [(7, 13 - t), (7, 10 - t), (9, 12 - t)], fill=PINK, outline=None)
    poly(d, [(17, 13 - t), (17, 10 - t), (15, 12 - t)], fill=PINK, outline=None)
    eye(d, 9, 16 - t, "sleep")
    eye(d, 14, 16 - t, "sleep")
    poly(d, [(11, 19 - t), (12, 19 - t), (11, 20 - t)], fill=PINK, outline=OUT)
    line(d, [(10, 20 - t), (10, 21 - t)], 1, OUT)
    line(d, [(11, 21 - t), (13, 21 - t)], 1, OUT)
    line(d, [(24, 27), (16, 31), (8, 30)], 2, PUR)
    line(d, [(7, 17 - t), (9, 19 - t)], 1, MAG)
    line(d, [(15, 17 - t), (13, 19 - t)], 1, MAG)
    return img


def frame_stretch():
    img = blank(); d = ImageDraw.Draw(img)
    ell(d, (2, 18), (16, 28), fill=PUR, outline=OUT)
    ell(d, (12, 12), (26, 26), fill=PUR, outline=OUT)
    ell(d, (16, 6), (30, 20), fill=PUR, outline=OUT)
    poly(d, [(17, 10), (18, 4), (22, 8)], fill=PUR, outline=OUT)
    poly(d, [(27, 10), (28, 4), (24, 8)], fill=PUR, outline=OUT)
    poly(d, [(18, 9), (19, 6), (21, 8)], fill=PINK, outline=None)
    poly(d, [(26, 9), (27, 6), (25, 8)], fill=PINK, outline=None)
    rect(d, (24, 20), (31, 24), fill=PUR, outline=OUT)
    rect(d, (24, 25), (31, 29), fill=PUR, outline=OUT)
    rect(d, (29, 20), (31, 24), fill=LITE, outline=OUT)
    rect(d, (29, 25), (31, 29), fill=LITE, outline=OUT)
    line(d, [(4, 20), (1, 14), (2, 9)], 2, PUR)
    rect(d, (1, 7), (3, 9), fill=MAG, outline=OUT)
    eye(d, 20, 12, "open")
    eye(d, 25, 12, "open")
    poly(d, [(22, 16), (24, 16), (23, 17)], fill=PINK, outline=OUT)
    line(d, [(22, 18), (23, 19)], 1, OUT)
    line(d, [(24, 18), (23, 19)], 1, OUT)
    line(d, [(20, 8), (20, 11)], 1, MAG)
    line(d, [(25, 8), (25, 11)], 1, DARK)
    line(d, [(19, 15), (13, 13)], 1, WHITE)
    line(d, [(19, 16), (13, 16)], 1, WHITE)
    line(d, [(27, 15), (31, 13)], 1, WHITE)
    return img


def frame_yawn():
    img = blank(); d = ImageDraw.Draw(img)
    base_cat(d, 0, 0, "down", "closed")
    ell(d, (9, 12), (11, 14), fill=BLACK, outline=OUT)
    poly(d, [(9, 14), (11, 14), (10, 15)], fill=PINK, outline=OUT)
    return img


def frame_groom():
    img = blank(); d = ImageDraw.Draw(img)
    base_cat(d, 0, 0, "curl", "closed")
    line(d, [(10, 19), (7, 15), (8, 12)], 2, PUR)
    rect(d, (7, 10), (9, 12), fill=LITE, outline=OUT)
    poly(d, [(9, 14), (10, 14), (9, 15)], fill=PINK, outline=OUT)
    return img


def frame_blink():
    img = blank(); d = ImageDraw.Draw(img)
    base_cat(d, 0, 0, "down", "closed")
    return img


def frame_chase(phase):
    img = blank(); d = ImageDraw.Draw(img)
    ell(d, (4, 16), (24, 26), fill=PUR, outline=OUT)
    ell(d, (20, 8), (31, 22), fill=PUR, outline=OUT)
    poly(d, [(22, 12), (23, 6), (26, 10)], fill=PUR, outline=OUT)
    poly(d, [(29, 12), (30, 6), (27, 10)], fill=PUR, outline=OUT)
    poly(d, [(23, 11), (24, 8), (25, 10)], fill=PINK, outline=None)
    poly(d, [(28, 11), (29, 8), (28, 10)], fill=PINK, outline=None)
    if phase == 0:
        rect(d, (6, 24), (10, 31), fill=PUR, outline=OUT)
        rect(d, (16, 24), (20, 31), fill=PUR, outline=OUT)
    else:
        rect(d, (8, 23), (12, 30), fill=PUR, outline=OUT)
        rect(d, (18, 23), (22, 30), fill=PUR, outline=OUT)
    line(d, [(4, 18), (1, 12), (2, 7)], 2, PUR)
    rect(d, (1, 5), (3, 7), fill=MAG, outline=OUT)
    eye(d, 24, 14, "open")
    eye(d, 28, 14, "open")
    poly(d, [(25, 18), (27, 18), (26, 19)], fill=PINK, outline=OUT)
    line(d, [(25, 20), (26, 21)], 1, OUT)
    line(d, [(27, 20), (26, 21)], 1, OUT)
    line(d, [(22, 10), (22, 13)], 1, MAG)
    line(d, [(28, 10), (28, 13)], 1, DARK)
    line(d, [(23, 17), (18, 15)], 1, WHITE)
    line(d, [(30, 17), (31, 16)], 1, WHITE)
    return img


def frame_groom2():
    img = blank(); d = ImageDraw.Draw(img)
    base_cat(d, 0, 0, "curl", "closed")
    line(d, [(10, 19), (13, 15), (12, 12)], 2, PUR)
    rect(d, (11, 10), (13, 12), fill=LITE, outline=OUT)
    return img


def frame_stretch2():
    img = frame_stretch()
    d = ImageDraw.Draw(img)
    rect(d, (30, 20), (31, 23), fill=LITE, outline=OUT)
    return img


def frame_sleep3():
    img = frame_sleep(0)
    d = ImageDraw.Draw(img)
    line(d, [(24, 27), (14, 29), (8, 25)], 2, PUR)
    return img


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
