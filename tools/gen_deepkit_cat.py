#!/usr/bin/env python3
"""Generate DeepKit Nyx full-body pixel-art frames (4-bit PROGMEM) + previews.

64x64 canvas, 1:1 pixels ("dots"), full-body 2D cat: head, ears, eyes,
whiskers, body, haunches, front legs, paws and a tail.  Each pixel is a 4-bit
palette index (0 = transparent).  Purple/pink palette, matching the reference.
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = H = 64
OUT_W = OUT_H = 64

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


def line(d, pts, width=1, fill=PUR):
    d.line(pts, fill=fill, width=width, joint="curve")


def thick(d, pts, width=4, fill=PUR, outline=OUT):
    d.line(pts, fill=outline, width=width + 2, joint="curve")
    d.line(pts, fill=fill, width=width, joint="curve")


def draw_head(d, ox=0, oy=0, eye="open", pupil=(0, 0), mouth="closed", tongue=False):
    def P(pts):
        return [(x + ox, y + oy) for x, y in pts]

    def M(pts):
        return [(W - 1 - x + ox, y + oy) for x, y in pts]

    # Ears, behind the head.
    ear = [(17, 14), (12, 1), (28, 7), (30, 17)]
    inner = [(19, 13), (16, 6), (26, 10), (27, 15)]
    for mirror in (False, True):
        pp = M if mirror else P
        poly(d, pp(ear), PUR)
        poly(d, pp(inner), PINK)
        line(d, pp([(21, 11), (19, 7), (23, 9)]), 1, MAG)
        line(d, pp([(24, 12), (23, 9), (26, 11)]), 1, MAG)

    # Head silhouette and cheek tufts.
    ell(d, (16 + ox, 6 + oy), (48 + ox, 34 + oy), fill=PUR)
    cheek = [(16, 22), (10, 25), (15, 29), (10, 33), (18, 35), (16, 38),
             (24, 38), (21, 33), (23, 28), (18, 25)]
    poly(d, P(cheek), LITE)
    poly(d, M(cheek), LITE)
    d.ellipse((16 + ox, 6 + oy, 48 + ox, 34 + oy), outline=OUT, width=1)
    ell(d, (23 + ox, 8 + oy), (41 + ox, 28 + oy), fill=LITE, outline=None)
    ell(d, (26 + ox, 8 + oy), (38 + ox, 14 + oy), fill=LAV, outline=None)

    # Magenta forehead M and cheek stripes.
    line(d, P([(24, 9), (27, 14), (32, 10), (37, 14), (40, 9)]), 1, MAG)
    line(d, P([(22, 13), (25, 17), (30, 14), (35, 17), (38, 13)]), 1, MAG)
    line(d, P([(32, 9), (32, 14)]), 1, MAG)
    for pts in ([(17, 27), (22, 29), (20, 33)], [(18, 33), (23, 35), (22, 38)]):
        line(d, P(pts), 1, MAG)
        line(d, M(pts), 1, MAG)

    # Eyes.
    if eye in ("open", "wide"):
        le = [(20, 20), (25, 17), (31, 20), (30, 26), (25, 27), (20, 24)]
        poly(d, P(le), LPINK)
        poly(d, M(le), LPINK)
        for cx, sx in ((25, 1), (38, -1)):
            ix = cx + sx * pupil[0] + ox
            iy = 22 + pupil[1] + oy
            r = 3 if eye == "open" else 4
            ell(d, (ix - r, iy - r), (ix + r, iy + r), fill=PINK)
            d.rectangle((ix - 1, iy - 2, ix, iy + 2), fill=BLACK)
            d.rectangle((ix - 2, iy - r + 1, ix - 1, iy - r + 2), fill=WHITE)
        line(d, P([(19, 18), (25, 15), (31, 18)]), 1, OUT)
        line(d, M([(19, 18), (25, 15), (31, 18)]), 1, OUT)
    elif eye == "squint":
        le = [(20, 20), (25, 18), (31, 20), (30, 24), (25, 25), (20, 22)]
        poly(d, P(le), LPINK)
        poly(d, M(le), LPINK)
        for cx, sx in ((25, 1), (38, -1)):
            ix = cx + sx * pupil[0] + ox
            iy = 22 + pupil[1] + oy
            ell(d, (ix - 2, iy - 2), (ix + 2, iy + 2), fill=PINK)
            d.rectangle((ix - 1, iy - 2, ix, iy + 2), fill=BLACK)
        line(d, P([(19, 19), (25, 17), (31, 19)]), 1, OUT)
        line(d, M([(19, 19), (25, 17), (31, 19)]), 1, OUT)
    else:  # closed
        line(d, P([(20, 22), (25, 25), (31, 22)]), 2, OUT)
        line(d, M([(20, 22), (25, 25), (31, 22)]), 2, OUT)
        line(d, P([(21, 21), (25, 24), (30, 21)]), 1, MAG)
        line(d, M([(21, 21), (25, 24), (30, 21)]), 1, MAG)

    # Nose and mouth.
    poly(d, P([(32, 28), (29, 31), (35, 31)]), PINK)
    line(d, P([(32, 28), (32, 31)]), 1, OUT)
    d.rectangle((31 + ox, 29 + oy, 32 + ox, 29 + oy), fill=LPINK)
    if mouth == "open":
        ell(d, (27 + ox, 31 + oy), (37 + ox, 38 + oy), fill=BLACK)
        if tongue:
            ell(d, (29 + ox, 34 + oy), (35 + ox, 38 + oy), fill=PINK, outline=None)
        else:
            ell(d, (29 + ox, 34 + oy), (35 + ox, 37 + oy), fill=DEEP, outline=None)
    else:
        line(d, P([(32, 31), (32, 34)]), 1, OUT)
        line(d, P([(32, 34), (27, 36)]), 1, OUT)
        line(d, P([(32, 34), (37, 36)]), 1, OUT)

    # White whiskers.
    for pts in ([(20, 30), (4, 27)], [(20, 33), (3, 33)], [(21, 36), (6, 40)]):
        line(d, P(pts), 1, WHITE)
        line(d, M(pts), 1, WHITE)


def draw_body_sit(d, ox=0, oy=0, leg=0, tail=0, paw=False):
    def P(pts):
        return [(x + ox, y + oy) for x, y in pts]

    # Tail, behind the body.
    tail_pts = [(44 + tail * 2, 48), (52 + tail * 2, 50), (57 + tail * 2, 44),
                (56 + tail * 2, 34), (51 + tail * 2, 27)]
    thick(d, P(tail_pts), 4, LITE)
    line(d, P(tail_pts), 1, LAV)
    ell(d, (49 + ox + tail * 2, 24 + oy), (55 + ox + tail * 2, 30 + oy), fill=MAG)

    # Body, belly, chest and haunches.
    ell(d, (20 + ox, 32 + oy), (44 + ox, 54 + oy), fill=PUR)
    ell(d, (24 + ox, 38 + oy), (40 + ox, 54 + oy), fill=LITE, outline=None)
    ell(d, (26 + ox, 34 + oy), (38 + ox, 42 + oy), fill=LAV, outline=None)
    ell(d, (28 + ox, 32 + oy), (36 + ox, 40 + oy), fill=LPINK, outline=None)
    ell(d, (16 + ox, 44 + oy), (26 + ox, 58 + oy), fill=LITE)
    ell(d, (38 + ox, 44 + oy), (48 + ox, 58 + oy), fill=LITE)
    d.ellipse((20 + ox, 32 + oy, 44 + ox, 54 + oy), outline=OUT, width=1)

    # Body stripes.
    for pts in ([(21, 38), (25, 42), (22, 46)], [(43, 38), (39, 42), (42, 46)],
                [(23, 48), (27, 50)], [(41, 48), (37, 50)]):
        line(d, P(pts), 1, MAG)

    # Front legs and paws.
    if paw:
        thick(d, P([(24, 48), (20, 42), (16, 38)]), 4, PUR)
        ell(d, (13 + ox, 35 + oy), (19 + ox, 41 + oy), fill=LPINK)
        line(d, P([(15, 39), (15, 41)]), 1, OUT)
        line(d, P([(17, 39), (17, 41)]), 1, OUT)
        thick(d, P([(40, 50), (41, 61)]), 4, PUR)
        ell(d, (38 + ox, 59 + oy), (44 + ox, 63 + oy), fill=LPINK)
        line(d, P([(40, 61), (40, 63)]), 1, OUT)
        line(d, P([(42, 61), (42, 63)]), 1, OUT)
    else:
        lpts = [(24, 50), (23, 61)] if leg == 0 else [(24, 50), (19, 60)]
        rpts = [(40, 50), (41, 61)] if leg == 0 else [(40, 50), (44, 60)]
        thick(d, P(lpts), 4, PUR)
        ell(d, (20 + ox, 59 + oy), (26 + ox, 63 + oy), fill=LPINK)
        line(d, P([(22, 61), (22, 63)]), 1, OUT)
        line(d, P([(24, 61), (24, 63)]), 1, OUT)
        thick(d, P(rpts), 4, PUR)
        ell(d, (38 + ox, 59 + oy), (44 + ox, 63 + oy), fill=LPINK)
        line(d, P([(40, 61), (40, 63)]), 1, OUT)
        line(d, P([(42, 61), (42, 63)]), 1, OUT)


def draw_paw(d, ox=0, oy=0):
    def P(pts):
        return [(x + ox, y + oy) for x, y in pts]

    thick(d, P([(24, 48), (20, 42), (16, 38)]), 4, PUR)
    ell(d, (13 + ox, 35 + oy), (19 + ox, 41 + oy), fill=LPINK)


def draw_body_sleep(d, breath=0, tail=0):
    oy = breath
    # Tail wrapped around the body.
    thick(d, [(50, 56 + oy), (57, 50 + oy), (56, 42 + oy), (50, 38 + oy)], 4, LITE)
    ell(d, (48, 35 + oy), (54, 41 + oy), fill=MAG)
    # Curled body.
    ell(d, (12, 40 + oy), (52, 62 + oy), fill=PUR)
    ell(d, (18, 48 + oy), (46, 62 + oy), fill=LITE, outline=None)
    ell(d, (18, 44 + oy), (30, 58 + oy), fill=LITE)
    ell(d, (34, 44 + oy), (46, 58 + oy), fill=LITE)
    d.ellipse((12, 40 + oy, 52, 62 + oy), outline=OUT, width=1)
    for pts in ([(18, 48 + oy), (22, 50 + oy)], [(42, 48 + oy), (38, 50 + oy)]):
        line(d, pts, 1, MAG)
    # Tucked paws.
    ell(d, (18, 58 + oy), (24, 62 + oy), fill=LPINK)
    ell(d, (40, 58 + oy), (46, 62 + oy), fill=LPINK)


def draw_body_stretch(d, bob=0, tail=0):
    oy = bob
    # Tail up.
    thick(d, [(44, 46 + oy), (52, 40 + oy), (55, 30 + oy), (51, 22 + oy)], 4, LITE)
    ell(d, (49, 19 + oy), (55, 25 + oy), fill=MAG)
    # Long body.
    ell(d, (12, 38 + oy), (52, 54 + oy), fill=PUR)
    ell(d, (16, 44 + oy), (48, 54 + oy), fill=LITE, outline=None)
    ell(d, (12, 42 + oy), (22, 54 + oy), fill=LITE)
    ell(d, (42, 42 + oy), (52, 54 + oy), fill=LITE)
    d.ellipse((12, 38 + oy, 52, 54 + oy), outline=OUT, width=1)
    for pts in ([(18, 44 + oy), (22, 46 + oy)], [(46, 44 + oy), (42, 46 + oy)]):
        line(d, pts, 1, MAG)
    # Extended front legs.
    thick(d, [(22, 50 + oy), (8, 60 + oy)], 4, PUR)
    ell(d, (5, 58 + oy), (11, 62 + oy), fill=LPINK)
    thick(d, [(42, 50 + oy), (56, 60 + oy)], 4, PUR)
    ell(d, (53, 58 + oy), (59, 62 + oy), fill=LPINK)


def cat_frame(pose="sit", eye="open", pupil=(0, 0), mouth="closed", tongue=False,
              lean=0, bob=0, leg=0, tail=0, breath=0):
    img = blank()
    d = ImageDraw.Draw(img)
    if pose == "sleep":
        draw_body_sleep(d, breath, tail)
        draw_head(d, 0, 12 + bob, eye, pupil, mouth, tongue)
    elif pose == "stretch":
        draw_body_stretch(d, bob, tail)
        draw_head(d, lean, 6 + bob, eye, pupil, mouth, tongue)
    else:
        draw_body_sit(d, lean, bob, leg, tail, paw=(pose in ("play", "groom")))
        draw_head(d, lean, bob, eye, pupil, mouth, tongue)
        if pose in ("play", "groom"):
            draw_paw(d, lean, bob)
    return img


FRAMES = {
    "CAT_SIT": cat_frame("sit"),
    "CAT_SIT2": cat_frame("sit", pupil=(0, 1), bob=1),
    "CAT_WALK1": cat_frame("sit", eye="squint", pupil=(-1, 0), lean=-1, leg=0, tail=-1),
    "CAT_WALK2": cat_frame("sit", eye="squint", pupil=(1, 0), lean=1, leg=1, tail=1),
    "CAT_PLAY1": cat_frame("play", eye="wide", pupil=(2, 1), mouth="open"),
    "CAT_PLAY2": cat_frame("play", eye="wide", pupil=(-2, 1), mouth="open"),
    "CAT_PLAY3": cat_frame("play", eye="wide", pupil=(0, 2), mouth="open"),
    "CAT_SLEEP": cat_frame("sleep", eye="closed", breath=0),
    "CAT_SLEEP2": cat_frame("sleep", eye="closed", breath=1),
    "CAT_SLEEP3": cat_frame("sleep", eye="closed", breath=2, tail=1),
    "CAT_STRETCH": cat_frame("stretch", eye="squint", mouth="open"),
    "CAT_STRETCH2": cat_frame("stretch", eye="squint", mouth="open", bob=1, pupil=(0, -1)),
    "CAT_YAWN": cat_frame("sit", eye="closed", mouth="open", bob=-1),
    "CAT_GROOM": cat_frame("groom", eye="squint", mouth="open", tongue=True),
    "CAT_GROOM2": cat_frame("groom", eye="squint", mouth="open", tongue=True, bob=1),
    "CAT_BLINK": cat_frame("sit", eye="closed"),
    "CAT_CHASE1": cat_frame("sit", eye="squint", pupil=(2, 0), lean=3, leg=0, tail=1),
    "CAT_CHASE2": cat_frame("sit", eye="squint", pupil=(-2, 0), lean=-3, leg=1, tail=-1),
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
    cell = OUT_W * 4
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
