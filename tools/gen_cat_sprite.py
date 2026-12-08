#!/usr/bin/env python3
"""Nyx, hand-drawn as a 32x32 pixel matrix and scaled 2x.

Black cat, red eyes, looking left at the laptop screen. The matrix is the
source of truth; there is no procedural ellipse drawing here. Four frames
combine open/blink eyes with the paw down/up typing pose.
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_H = os.path.join(ROOT, "src", "core", "deepkit_cat_sprite.h")
OUT_PNG = os.path.join(ROOT, "screenshots", "cat_sprite_preview.png")

GRID = 32
SCALE = 2
W = H = GRID * SCALE

PALETTE = [
    (0, 0, 0),          # 0 transparent
    (2, 4, 10),         # 1 outline
    (10, 14, 24),       # 2 fur dark
    (46, 56, 74),       # 3 paw / muzzle
    (78, 92, 116),      # 4 fur highlight
    (255, 59, 78),      # 5 red eye
    (150, 20, 42),      # 6 red eye shadow
    (248, 250, 252),    # 7 white glint
    (255, 107, 129),    # 8 pink nose / inner ear
    (95, 207, 160),     # 9 mint rim
    (225, 29, 72),      # 10 collar
    (242, 193, 78),     # 11 gold tag
    (120, 20, 38),      # 12 ear red
    (4, 6, 12),         # 13 shadow
    (8, 6, 12),         # 14 eye dark
    (255, 255, 255),    # 15 white
]
NAME = ["TRANSPARENT", "OUTLINE", "FUR_DARK", "PAW", "HIGHLIGHT", "RED",
        "RED_DARK", "GLINT", "PINK", "MINT_RIM", "COLLAR", "GOLD", "EAR",
        "SHADOW", "EYE_DARK", "WHITE"]
C = {name: PALETTE[i] for i, name in enumerate(NAME)}
CHAR_INDEX = {".": 0, "#": 1, "k": 2, "d": 3, "g": 4, "r": 5, "R": 6,
              "w": 7, "p": 8, "m": 9, "c": 10, "y": 11, "e": 12}

# Hand-authored 32x32 matrix. k black fur, # outline, d paw/muzzle,
# r red eye, R eye shadow, w glint, p pink, c collar, y tag, m rim light.
ART_DOWN = """
................................
.......####..........####.......
......#keek#........#keek#......
.....#keeeek#......#keeeek#.....
.....##keeek##kkkk#keeeek##.....
......########kkkk########......
.....##kkkkkkkkkkkkkkkkk##......
.....m#kkkkkkkkkkkkkkkkk##......
.....m#kkkkkkkkkkkkkkkkk##......
.....m#wrrrrr#k#wrrrrr#k##......
.....m#RRrrrr#k#RRrrrr#k##......
.....m#RRrrrr#k#RRrrrr#k##......
.....m#RRrrrr#k#RRrrrr#k##......
.....m#drrrrd#d#drrrrk#k##......
.....mppdddddddddkkkkkkk##......
.....mppdddddddddkkkkkkk##......
.....m#####dddddkkkkkkkk##......
......d#dddddddkkkkkkkk##.......
.......##kkkkkkkkkkkkk##........
.........#cccccccccccccc##......
.........#cccccyyyyycccc####....
..........##kk#yyyyy#kkkk###k#..
..........##kdddddddddkkk##.#k#.
..........##dddddddddddkk##..#k#
.......#k.k#dddddddddddkk##..#k#
......#kk.##dddddddddddkk##..#k#
.....#kkk.##dddddddddddkk##.#k#.
.....#kkk#kddddddddddkkkk##k#...
.....#k###kkkkkkkkkkkkkkkk##....
#dddddd##kkkkk#ddddddd#kk##.....
#d#d#d###kkkkk#d#d#d#d#k##......
................................
""".strip().splitlines()

ART_UP = """
................................
.......####..........####.......
......#keek#........#keek#......
.....#keeeek#......#keeeek#.....
.....##keeek##kkkk#keeeek##.....
......########kkkk########......
.....##kkkkkkkkkkkkkkkkk##......
.....m#kkkkkkkkkkkkkkkkk##......
.....m#kkkkkkkkkkkkkkkkk##......
.....m#wrrrrr#k#wrrrrr#k##......
.....m#RRrrrr#k#RRrrrr#k##......
.....m#RRrrrr#k#RRrrrr#k##......
.....m#RRrrrr#k#RRrrrr#k##......
.....m#drrrrd#d#drrrrk#k##......
.....mppdddddddddkkkkkkk##......
.....mppdddddddddkkkkkkk##......
.....m#####dddddkkkkkkkk##......
......d#dddddddkkkkkkkk##.......
.......##kkkkkkkkkkkkk##........
.........#cccccccccccccc##......
.........#cccccyyyyycccc####....
..........##kk#yyyyy#kkkk###k#..
..........##kdddddddddkkk##.#k#.
........#.k#dddddddddddkk##..#k#
.......#k.##dddddddddddkk##..#k#
......#kk.##dddddddddddkk##..#k#
.....####.##dddddddddddkk##.#k#.
.....#ddd.d#ddddddddddkkkk##k#..
.....#ddddd#kkkkkkkkkkkkkk##....
.....#d#d#d#kk#ddddddd#kk##.....
.......##kkkkk#d#d#d#d#k##......
................................
""".strip().splitlines()

# Closed eyes: black lids with a thin red slit, still angled toward the screen.
BLINK = {
    9: ".....m#kkkkkk#k#kkkkkk#k##......",
    10: ".....m#kkkkkk#k#kkkkkk#k##......",
    11: ".....m#kRRRRk#k#kRRRRk#k##......",
    12: ".....m#kkkkkk#k#kkkkkk#k##......",
    13: ".....m#dddddd#d#dddddd#k##......"
}


def frame_rows(paw_up=False, blink=False):
    rows = list(ART_UP if paw_up else ART_DOWN)
    if blink:
        for y, row in BLINK.items():
            rows[y] = row
    return rows


def draw_cat(blink=False, paw_up=False):
    rows = frame_rows(paw_up=paw_up, blink=blink)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for gy, row in enumerate(rows):
        for gx, ch in enumerate(row):
            if ch == ".":
                continue
            color = C[NAME[CHAR_INDEX[ch]]]
            for dy in range(SCALE):
                for dx in range(SCALE):
                    img.putpixel((gx * SCALE + dx, gy * SCALE + dy), (*color, 255))
    return img


def rgb565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def main():
    frames = []
    for blink in (False, True):
        for paw_up in (False, True):
            frames.append(draw_cat(blink=blink, paw_up=paw_up))

    scale = 6
    sheet = Image.new("RGBA", (W * scale * 4 + 30, H * scale), (10, 12, 22, 255))
    for i, frame in enumerate(frames):
        big = frame.resize((W * scale, H * scale), Image.NEAREST)
        sheet.alpha_composite(big, (i * (W * scale + 10), 0))
    os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)
    sheet.convert("RGB").save(OUT_PNG)

    lines = []
    lines.append("// Generated by tools/gen_cat_sprite.py. Do not edit by hand.")
    lines.append("#ifndef __DEEPKIT_CAT_SPRITE_H__")
    lines.append("#define __DEEPKIT_CAT_SPRITE_H__")
    lines.append("#include <stdint.h>")
    lines.append("")
    lines.append("constexpr int DK_CAT_W = %d;" % W)
    lines.append("constexpr int DK_CAT_H = %d;" % H)
    lines.append("constexpr int DK_CAT_FRAMES = 4;")
    lines.append("")
    lines.append("const uint16_t DK_CAT_PALETTE[16] = {")
    for i, (r, g, b) in enumerate(PALETTE):
        lines.append("    0x%04X, // %d %s" % (rgb565(r, g, b), i, NAME[i]))
    lines.append("};")
    lines.append("")
    for fi, frame in enumerate(frames):
        idx = []
        for y in range(H):
            for x in range(W):
                r, g, b, a = frame.getpixel((x, y))
                if a == 0:
                    idx.append(0)
                    continue
                best, bestd = 0, 1 << 30
                for i, (pr, pg, pb) in enumerate(PALETTE[1:], 1):
                    dr, dg, db = r - pr, g - pg, b - pb
                    dist = dr * dr + dg * dg + db * db
                    if dist < bestd:
                        best, bestd = i, dist
                idx.append(best)
        packed = []
        for i in range(0, len(idx), 2):
            packed.append((idx[i] << 4) | (idx[i + 1] if i + 1 < len(idx) else 0))
        lines.append("// frame %d: %s" % (fi, ("blink" if fi >= 2 else "open") + ", " + ("paw up" if fi & 1 else "paw down")))
        lines.append("const uint8_t DK_CAT_FRAME_%d[%d] = {" % (fi, len(packed)))
        for i in range(0, len(packed), 16):
            lines.append("    " + ", ".join("0x%02X" % b for b in packed[i:i + 16]) + ",")
        lines.append("};")
    lines.append("")
    lines.append("const uint8_t *const DK_CAT_FRAMES_PTR[DK_CAT_FRAMES] = {")
    for fi in range(len(frames)):
        lines.append("    DK_CAT_FRAME_%d," % fi)
    lines.append("};")
    lines.append("")
    lines.append("#endif")
    open(OUT_H, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("wrote %s and %s bytes: %d" % (OUT_H, OUT_PNG, os.path.getsize(OUT_H)))


if __name__ == "__main__":
    main()
