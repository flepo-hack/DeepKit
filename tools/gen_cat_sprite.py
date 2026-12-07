#!/usr/bin/env python3
"""Generate the Nyx cat sprite used by the home scene.

The sprite is hand-built from primitives at 1x, then exported as a 4-bit
indexed bitmap. Four frames cover the typing loop: eyes open/closed and the
front paw down/up. Keeping it in flash means the cat has a fixed, deliberate
silhouette instead of a pile of live ellipses.
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_H = os.path.join(ROOT, "src", "core", "deepkit_cat_sprite.h")
OUT_PNG = os.path.join(ROOT, "screenshots", "cat_sprite_preview.png")

W, H = 64, 64

# Palette index 0 is transparent. The rest is ordered by role, not by hue.
PALETTE = [
    (0, 0, 0),          # 0 transparent
    (26, 20, 36),       # 1 outline
    (58, 44, 78),       # 2 fur dark
    (94, 74, 122),      # 3 fur
    (126, 104, 154),    # 4 fur light
    (164, 142, 190),    # 5 fur highlight
    (242, 230, 214),    # 6 cream
    (214, 196, 178),    # 7 cream shadow
    (240, 138, 168),    # 8 pink
    (192, 90, 122),     # 9 pink dark
    (125, 255, 196),    # 10 mint eye
    (18, 14, 26),       # 11 eye dark
    (255, 255, 255),    # 12 white
    (242, 193, 78),     # 13 gold
    (95, 207, 160),     # 14 mint rim
    (12, 12, 22),       # 15 shadow
]
NAME = ["TRANSPARENT", "OUTLINE", "FUR_DARK", "FUR", "FUR_LIGHT", "FUR_HI",
        "CREAM", "CREAM_SHADOW", "PINK", "PINK_DARK", "MINT", "EYE_DARK",
        "WHITE", "GOLD", "MINT_RIM", "SHADOW"]
C = {name: PALETTE[i] for i, name in enumerate(NAME)}


def draw_cat(blink=False, paw_up=False):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def ellipse(box, fill, outline=None, width=1):
        d.ellipse(box, fill=C[fill], outline=C[outline] if outline else None, width=width)

    def poly(points, fill, outline=None, width=1):
        d.polygon(points, fill=C[fill], outline=C[outline] if outline else None, width=width)

    def line(points, fill, width=1):
        d.line(points, fill=C[fill], width=width, joint="curve")

    # --- body silhouette --------------------------------------------------
    body = [(17, 31), (13, 40), (13, 53), (18, 61), (27, 63),
            (40, 63), (50, 60), (55, 51), (53, 39), (45, 31), (35, 28), (24, 28)]
    poly(body, "FUR", "OUTLINE")

    # chest / belly light, then the darker back
    ellipse((15, 37, 32, 58), "FUR_LIGHT")
    ellipse((17, 39, 31, 57), "CREAM")
    ellipse((18, 50, 28, 58), "CREAM_SHADOW")
    poly([(38, 31), (48, 34), (54, 44), (53, 56), (44, 60), (36, 55)], "FUR_DARK")

    # --- haunch -----------------------------------------------------------
    ellipse((34, 41, 58, 64), "FUR", "OUTLINE")
    ellipse((36, 43, 50, 55), "FUR_LIGHT")
    ellipse((46, 52, 58, 63), "FUR_DARK")
    for sx in (40, 45, 50):
        line([(sx, 45), (sx + 2, 49), (sx + 1, 53)], "FUR_DARK", 1)
    ellipse((41, 58, 55, 64), "FUR_DARK")
    ellipse((43, 60, 53, 64), "CREAM_SHADOW")
    for tx in (45, 48, 51):
        line([(tx, 61), (tx, 63)], "OUTLINE", 1)

    # --- tail, curling in front of the haunch ----------------------------
    line([(50, 62), (60, 59), (64, 52), (63, 44), (59, 38)], "OUTLINE", 8)
    line([(50, 62), (60, 59), (64, 52), (63, 44), (59, 38)], "FUR_DARK", 6)
    line([(52, 61), (60, 57), (62, 51), (61, 45), (59, 40)], "FUR", 3)
    ellipse((56, 36, 62, 42), "CREAM", "OUTLINE")
    line([(57, 38), (59, 39), (60, 41)], "CREAM_SHADOW", 1)

    # --- front legs -------------------------------------------------------
    # right (far) leg
    poly([(22, 43), (31, 43), (33, 57), (31, 62), (23, 63), (20, 58)], "FUR", "OUTLINE")
    ellipse((20, 57, 32, 64), "CREAM", "OUTLINE")
    for tx in (23, 26, 29):
        line([(tx, 59), (tx, 63)], "OUTLINE", 1)

    # left (near) arm: reaches the keyboard, or lifts while typing
    if paw_up:
        line([(21, 42), (18, 47), (15, 49)], "OUTLINE", 7)
        line([(21, 42), (18, 47), (15, 49)], "FUR", 5)
        ellipse((10, 47, 20, 55), "CREAM", "OUTLINE")
        for tx in (12, 15, 18):
            line([(tx, 50), (tx, 53)], "OUTLINE", 1)
    else:
        line([(21, 42), (16, 53), (10, 61)], "OUTLINE", 7)
        line([(21, 42), (16, 53), (10, 61)], "FUR", 5)
        ellipse((1, 57, 14, 63), "CREAM", "OUTLINE")
        for tx in (4, 7, 10, 13):
            line([(tx, 60), (tx, 62)], "OUTLINE", 1)

    # --- ears -------------------------------------------------------------
    poly([(12, 15), (16, 0), (27, 10)], "FUR", "OUTLINE")
    poly([(29, 10), (40, 0), (44, 15)], "FUR", "OUTLINE")
    poly([(16, 12), (18, 3), (24, 10)], "PINK", "PINK_DARK")
    poly([(33, 10), (38, 3), (41, 12)], "PINK", "PINK_DARK")

    # --- head -------------------------------------------------------------
    ellipse((11, 4, 45, 34), "FUR", "OUTLINE")
    # lit side and shadow side
    ellipse((13, 6, 33, 27), "FUR_LIGHT")
    poly([(40, 9), (45, 17), (43, 28), (37, 31), (35, 26)], "FUR_DARK")
    # forehead tabby marks
    line([(26, 6), (26, 12)], "FUR_DARK", 1)
    line([(22, 7), (21, 13)], "FUR_DARK", 1)
    line([(30, 7), (31, 13)], "FUR_DARK", 1)
    # cheek fluff
    line([(13, 20), (10, 23), (13, 25)], "FUR_LIGHT", 1)
    line([(43, 20), (46, 23), (43, 26)], "FUR_DARK", 1)

    # muzzle
    ellipse((14, 21, 38, 34), "CREAM")
    ellipse((16, 28, 30, 34), "CREAM_SHADOW")
    poly([(21, 23), (26, 23), (23, 26)], "PINK", "OUTLINE")
    line([(23, 26), (19, 29)], "OUTLINE", 1)
    line([(23, 26), (27, 29)], "OUTLINE", 1)
    line([(23, 26), (23, 28)], "OUTLINE", 1)

    # eyes
    if blink:
        line([(16, 20), (19, 22), (22, 22), (24, 20)], "OUTLINE", 1)
        line([(31, 20), (34, 22), (37, 22), (39, 20)], "OUTLINE", 1)
        line([(16, 18), (19, 17), (22, 18)], "FUR_DARK", 1)
        line([(31, 18), (34, 17), (37, 18)], "FUR_DARK", 1)
    else:
        for ex in (16, 31):
            ellipse((ex, 15, ex + 8, 23), "MINT", "OUTLINE")
            # pupils sit toward the screen, so the cat reads as looking at the code
            ellipse((ex + 2, 16, ex + 4, 22), "EYE_DARK")
            d.point((ex + 1, 16), fill=C["WHITE"])
            d.point((ex + 1, 17), fill=C["WHITE"])
            line([(ex - 1, 14), (ex + 4, 13), (ex + 8, 14)], "OUTLINE", 1)

    # whiskers
    for yy, end in ((24, 22), (26, 26), (28, 30)):
        # the left whiskers are foreshortened: the cat is turned toward the screen
        line([(15, yy), (10, end)], "CREAM", 1)
        line([(37, yy), (49, end)], "CREAM", 1)

    # collar and tag
    d.rounded_rectangle((17, 32, 40, 37), radius=2, fill=C["PINK"], outline=C["PINK_DARK"])
    d.rectangle((27, 36, 31, 40), fill=C["GOLD"], outline=C["OUTLINE"])

    # --- rim light from the laptop ---------------------------------------
    line([(13, 12), (13, 24)], "MINT_RIM", 1)
    line([(15, 8), (18, 5)], "MINT_RIM", 1)
    line([(13, 39), (14, 52)], "MINT_RIM", 1)
    line([(10, 58), (14, 51)], "MINT_RIM", 1)
    # a few fur strokes
    line([(19, 7), (22, 6)], "FUR_HI", 1)
    line([(39, 46), (43, 48)], "FUR_HI", 1)
    line([(55, 53), (58, 50)], "FUR_LIGHT", 1)

    return img


def to_indices(img):
    idx = []
    for y in range(H):
        for x in range(W):
            r, g, b, a = img.getpixel((x, y))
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
    return idx


def rgb565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def main():
    frames = []
    for blink in (False, True):
        for paw_up in (False, True):
            frames.append(draw_cat(blink=blink, paw_up=paw_up))

    # contact sheet for review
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
        idx = to_indices(frame)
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
    lines.append("    DK_CAT_FRAME_0, DK_CAT_FRAME_1, DK_CAT_FRAME_2, DK_CAT_FRAME_3,")
    lines.append("};")
    lines.append("")
    lines.append("#endif // __DEEPKIT_CAT_SPRITE_H__")
    with open(OUT_H, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", OUT_H, "and", OUT_PNG, "bytes:", os.path.getsize(OUT_H))


if __name__ == "__main__":
    main()
