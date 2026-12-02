#!/usr/bin/env python3
"""Generate the DeepKit pixel-art cat frames (1-bit PROGMEM) + previews.

Design canvas is 32x32; every frame is upscaled 2x with NEAREST so the
on-device result is a chunky 64x64 pixel-art sprite.
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = H = 32
SCALE = 2
OUT_W = OUT_H = W * SCALE


def blank():
    return Image.new("1", (W, H), 0)


def poly(d, pts):
    d.polygon(pts, fill=1)


def ell(d, p0, p1):
    d.ellipse((p0[0], p0[1], p1[0], p1[1]), fill=1)


def rect(d, p0, p1):
    d.rectangle((p0[0], p0[1], p1[0], p1[1]), fill=1)


def line(d, pts, width=2):
    d.line(pts, fill=1, width=width, joint="curve")


def hole(d, p0, p1):
    d.rectangle((p0[0], p0[1], p1[0], p1[1]), fill=0)


def tail(d, bs, mode):
    if mode == "down":
        line(d, [(18 + bs, 25), (24 + bs, 28), (28 + bs, 30)], 2)
        rect(d, (27 + bs, 29), (29 + bs, 31))
    elif mode == "up":
        line(d, [(18 + bs, 24), (25 + bs, 20), (28 + bs, 22)], 2)
        rect(d, (27 + bs, 21), (29 + bs, 23))
    elif mode == "curl":
        line(d, [(18 + bs, 26), (25 + bs, 30), (29 + bs, 27)], 2)
        rect(d, (28 + bs, 26), (30 + bs, 28))


def base_cat(d, body_shift=0, leg_phase=0, tail_mode="down", eyes="open"):
    bs = body_shift
    # tail first (behind body)
    tail(d, bs, tail_mode)

    # body: rounded torso + haunches
    ell(d, (4 + bs, 12), (18 + bs, 29))
    ell(d, (2 + bs, 24), (20 + bs, 31))
    # head
    ell(d, (3 + bs, 2), (17 + bs, 16))
    # ears
    poly(d, [(4 + bs, 5), (5 + bs, 0), (9 + bs, 4)])
    poly(d, [(15 + bs, 5), (16 + bs, 0), (12 + bs, 4)])

    # front legs (alternate)
    if leg_phase == 0:
        rect(d, (5 + bs, 24), (8 + bs, 31))
        rect(d, (13 + bs, 24), (16 + bs, 31))
    else:
        rect(d, (4 + bs, 24), (7 + bs, 31))
        rect(d, (14 + bs, 24), (17 + bs, 31))
    # gap between the legs
    hole(d, (9 + bs, 26), (12 + bs, 31))

    # eyes
    if eyes == "open":
        hole(d, (7 + bs, 8), (8 + bs, 9))
        hole(d, (12 + bs, 8), (13 + bs, 9))
    elif eyes == "closed":
        hole(d, (7 + bs, 9), (8 + bs, 9))
        hole(d, (12 + bs, 9), (13 + bs, 9))
    elif eyes == "happy":
        hole(d, (7 + bs, 9), (8 + bs, 9))
        hole(d, (12 + bs, 9), (13 + bs, 9))
        hole(d, (7 + bs, 8), (7 + bs, 8))
        hole(d, (13 + bs, 8), (13 + bs, 8))

    # nose + smile
    hole(d, (9 + bs, 11), (10 + bs, 11))
    hole(d, (8 + bs, 12), (8 + bs, 12))
    hole(d, (9 + bs, 13), (10 + bs, 13))
    hole(d, (11 + bs, 12), (11 + bs, 12))


def frame_sit():
    img = blank()
    d = ImageDraw.Draw(img)
    base_cat(d, body_shift=0, leg_phase=0, tail_mode="down", eyes="open")
    return img


def frame_sit2():
    img = blank()
    d = ImageDraw.Draw(img)
    base_cat(d, body_shift=0, leg_phase=1, tail_mode="curl", eyes="open")
    return img


def frame_walk1():
    img = blank()
    d = ImageDraw.Draw(img)
    base_cat(d, body_shift=1, leg_phase=0, tail_mode="up", eyes="open")
    return img


def frame_walk2():
    img = blank()
    d = ImageDraw.Draw(img)
    base_cat(d, body_shift=0, leg_phase=1, tail_mode="down", eyes="open")
    return img


def frame_play1():
    img = blank()
    d = ImageDraw.Draw(img)
    base_cat(d, body_shift=1, leg_phase=0, tail_mode="up", eyes="happy")
    # raised paw reaching left toward the ball
    line(d, [(10, 19), (5, 13), (3, 10)], 2)
    rect(d, (1, 8), (3, 10))
    return img


def frame_play2():
    img = blank()
    d = ImageDraw.Draw(img)
    base_cat(d, body_shift=0, leg_phase=0, tail_mode="up", eyes="happy")
    # paw forward
    line(d, [(10, 19), (7, 16), (5, 16)], 2)
    rect(d, (3, 15), (5, 17))
    return img


def frame_play3():
    img = blank()
    d = ImageDraw.Draw(img)
    base_cat(d, body_shift=-1, leg_phase=1, tail_mode="curl", eyes="happy")
    # raised paw reaching right
    line(d, [(10, 19), (16, 14), (19, 12)], 2)
    rect(d, (18, 10), (20, 12))
    return img


def frame_sleep(tall=0):
    img = blank()
    d = ImageDraw.Draw(img)
    t = tall
    # curled body
    ell(d, (2, 16 - t), (30, 31))
    # head tucked on the left
    ell(d, (5, 11 - t), (19, 23))
    # ears
    poly(d, [(6, 14 - t), (6, 9 - t), (10, 12 - t)])
    poly(d, [(18, 14 - t), (18, 9 - t), (14, 12 - t)])
    # closed eyes
    hole(d, (9, 16 - t), (10, 16 - t))
    hole(d, (14, 16 - t), (15, 16 - t))
    # nose + smile
    hole(d, (11, 19 - t), (12, 19 - t))
    hole(d, (10, 20 - t), (10, 20 - t))
    hole(d, (11, 21 - t), (12, 21 - t))
    hole(d, (13, 20 - t), (13, 20 - t))
    # tail wrapped around the front
    line(d, [(24, 27), (16, 31), (8, 30)], 2)
    return img


def frame_stretch():
    img = blank()
    d = ImageDraw.Draw(img)
    # rear body
    ell(d, (2, 18), (16, 28))
    # front body
    ell(d, (12, 12), (26, 26))
    # head
    ell(d, (16, 6), (30, 20))
    # ears
    poly(d, [(17, 10), (18, 4), (22, 8)])
    poly(d, [(27, 10), (28, 4), (24, 8)])
    # front legs forward
    rect(d, (24, 20), (31, 24))
    rect(d, (24, 25), (31, 29))
    # tail up
    line(d, [(4, 20), (1, 14), (2, 9)], 2)
    rect(d, (1, 7), (3, 9))
    # face
    hole(d, (20, 12), (21, 13))
    hole(d, (25, 12), (26, 13))
    hole(d, (22, 16), (23, 16))
    hole(d, (21, 17), (21, 17))
    hole(d, (22, 18), (23, 18))
    hole(d, (24, 17), (24, 17))
    return img


def frame_yawn():
    img = blank()
    d = ImageDraw.Draw(img)
    base_cat(d, body_shift=0, leg_phase=0, tail_mode="down", eyes="closed")
    hole(d, (9, 12), (11, 14))
    return img


def frame_groom():
    img = blank()
    d = ImageDraw.Draw(img)
    base_cat(d, body_shift=0, leg_phase=0, tail_mode="curl", eyes="closed")
    line(d, [(10, 19), (7, 15), (8, 12)], 2)
    rect(d, (7, 10), (9, 12))
    return img


def frame_blink():
    img = blank()
    d = ImageDraw.Draw(img)
    base_cat(d, body_shift=0, leg_phase=0, tail_mode="down", eyes="closed")
    return img


def frame_chase(phase):
    img = blank()
    d = ImageDraw.Draw(img)
    # stretched running body
    ell(d, (4, 16), (24, 26))
    # head
    ell(d, (20, 8), (31, 22))
    # ears
    poly(d, [(22, 12), (23, 6), (26, 10)])
    poly(d, [(29, 12), (30, 6), (27, 10)])
    # legs
    if phase == 0:
        rect(d, (6, 24), (10, 31))
        rect(d, (16, 24), (20, 31))
    else:
        rect(d, (8, 23), (12, 30))
        rect(d, (18, 23), (22, 30))
    # tail up
    line(d, [(4, 18), (1, 12), (2, 7)], 2)
    rect(d, (1, 5), (3, 7))
    # face
    hole(d, (24, 14), (25, 15))
    hole(d, (28, 14), (29, 15))
    hole(d, (25, 18), (26, 18))
    hole(d, (24, 19), (24, 19))
    hole(d, (25, 20), (26, 20))
    hole(d, (27, 19), (27, 19))
    return img


def frame_groom2():
    img = blank()
    d = ImageDraw.Draw(img)
    base_cat(d, body_shift=0, leg_phase=0, tail_mode="curl", eyes="closed")
    line(d, [(10, 19), (13, 15), (12, 12)], 2)
    rect(d, (11, 10), (13, 12))
    return img


def frame_stretch2():
    img = frame_stretch()
    d = ImageDraw.Draw(img)
    hole(d, (22, 16), (24, 18))
    return img


def frame_sleep3():
    img = frame_sleep(0)
    d = ImageDraw.Draw(img)
    line(d, [(24, 27), (14, 29), (8, 25)], 2)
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
    img = up(img).convert("1")
    px = img.load()
    row_bytes = OUT_W // 8
    out = []
    for y in range(OUT_H):
        for bx in range(row_bytes):
            b = 0
            for bit in range(8):
                if px[bx * 8 + bit, y]:
                    b |= 1 << (7 - bit)
            out.append(b)
    return out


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
    for name, img in FRAMES.items():
        bits = to_bits(img)
        lines.append(f"static const unsigned char {name}[] PROGMEM = {{")
        for i in range(0, len(bits), 16):
            lines.append("    " + ", ".join("0x%02X" % b for b in bits[i : i + 16]) + ",")
        lines.append("};")
        lines.append(f"#define {name}_W {OUT_W}")
        lines.append(f"#define {name}_H {OUT_H}")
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
    sheet = Image.new("RGB", (cols * (cell + pad) + pad, rows * (cell + pad + 14) + pad), (10, 18, 32))
    from PIL import ImageDraw as ID, ImageFont
    sd = ID.Draw(sheet)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 10)
    for i, (name, img) in enumerate(FRAMES.items()):
        c = i % cols
        r = i // cols
        x = pad + c * (cell + pad)
        y = pad + r * (cell + pad + 14)
        big = up(img).resize((cell, cell), Image.NEAREST).convert("RGB")
        # cyan on navy
        big = Image.eval(big.convert("L"), lambda v: v)
        big = Image.merge("RGB", (
            big.point(lambda v: 34 if v else 10),
            big.point(lambda v: 211 if v else 18),
            big.point(lambda v: 238 if v else 32),
        ))
        sheet.paste(big, (x, y))
        sd.text((x, y + cell + 2), name, font=font, fill=(150, 190, 220))
    sheet.save(os.path.join(outdir, "deepkit_cat_frames.png"))


def main():
    header = os.path.join(ROOT, "src/core/deepkit_cat_assets.h")
    emit_header(header)
    emit_previews(os.path.join(ROOT, "screenshots"))
    print("wrote", header, "and screenshots/deepkit_cat_frames.png")


if __name__ == "__main__":
    main()
