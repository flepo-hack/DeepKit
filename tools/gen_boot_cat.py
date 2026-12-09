#!/usr/bin/env python3
"""Generate the static DeepKit boot cat.

This is the cat shown on the boot screen and on the home screen after the
typing scene was removed.  It is a different cat from the old Nyx typing
sprite: a white cat with red eyes, a red collar and a gold tag.  The sprite is
hand-built from primitives at 8x and reduced with NEAREST, then exported as a
4-bit indexed bitmap so the firmware only stores 2048 bytes.
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_H = os.path.join(ROOT, "src", "core", "deepkit_boot_cat.h")
OUT_PNG = os.path.join(ROOT, "screenshots", "deepkit_boot_cat.png")

W, H = 64, 64

# Index 0 is transparent.  The palette is ordered by role.
PALETTE = [
    (0, 0, 0),          # 0 transparent
    (24, 22, 28),       # 1 outline
    (176, 172, 180),    # 2 fur shadow
    (226, 224, 230),    # 3 fur
    (250, 250, 252),    # 4 fur highlight
    (238, 154, 178),    # 5 inner ear
    (242, 109, 138),    # 6 nose
    (255, 42, 60),      # 7 red eye
    (150, 14, 34),      # 8 red eye dark
    (217, 32, 48),      # 9 collar
    (242, 193, 78),     # 10 gold tag
    (255, 255, 255),    # 11 white
    (214, 214, 220),    # 12 whisker
    (255, 255, 255),    # 13 eye glint
    (120, 116, 126),    # 14 grey
    (10, 8, 12),        # 15 shadow
]
NAME = [
    "TRANSPARENT", "OUTLINE", "FUR_SHADOW", "FUR", "FUR_HI", "INNER_EAR",
    "NOSE", "EYE_RED", "EYE_DARK", "COLLAR", "GOLD", "WHITE", "WHISKER",
    "GLINT", "GREY", "SHADOW",
]
C = {name: PALETTE[i] for i, name in enumerate(NAME)}


def draw_cat():
    S = 8
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def box(b):
        return tuple(int(v * S) for v in b)

    def pts(points):
        return [(int(x * S), int(y * S)) for x, y in points]

    def ellipse(b, fill, outline=None, width=1):
        d.ellipse(
            box(b),
            fill=C[fill],
            outline=C[outline] if outline else None,
            width=max(1, int(width * S)),
        )

    def poly(points, fill, outline=None, width=1):
        p = pts(points)
        d.polygon(p, fill=C[fill])
        if outline:
            d.line(p + [p[0]], fill=C[outline], width=max(1, int(width * S)), joint="curve")

    def line(points, fill, width=1):
        d.line(pts(points), fill=C[fill], width=max(1, int(width * S)), joint="curve")

    def pixel(x, y, fill):
        d.rectangle((int(x * S), int(y * S), int(x * S + S - 1), int(y * S + S - 1)), fill=C[fill])

    # --- tail: one curl to the right ------------------------------------
    line([(44, 60), (55, 58), (60, 52), (61, 44), (57, 38)], "OUTLINE", 7)
    line([(44, 60), (55, 58), (60, 52), (61, 44), (57, 38)], "FUR_SHADOW", 5)
    line([(45, 58), (54, 56), (58, 51), (59, 45), (57, 41)], "FUR", 2)

    # --- body: sitting, with a pale chest ------------------------------
    ellipse((19, 38, 49, 63), "FUR", "OUTLINE", 2)
    ellipse((34, 42, 49, 63), "FUR_SHADOW")
    ellipse((24, 44, 40, 63), "FUR_HI")
    ellipse((26, 54, 39, 63), "WHITE")

    # --- head and ears --------------------------------------------------
    ellipse((8, 6, 56, 40), "FUR", "OUTLINE", 2)
    ellipse((32, 11, 54, 36), "FUR_SHADOW")
    poly([(9, 19), (13, 0), (31, 10)], "FUR", "OUTLINE", 2)
    poly([(33, 10), (51, 0), (55, 19)], "FUR", "OUTLINE", 2)
    poly([(15, 14), (17, 4), (27, 10)], "INNER_EAR", "OUTLINE", 1)
    poly([(37, 10), (47, 4), (49, 14)], "INNER_EAR", "OUTLINE", 1)

    # --- muzzle, eyes, nose --------------------------------------------
    ellipse((14, 23, 50, 40), "FUR_HI")
    ellipse((18, 30, 46, 40), "WHITE")

    # Solid red eyes, aimed slightly toward the viewer.
    for ex in (17, 35):
        ellipse((ex, 17, ex + 12, 31), "EYE_RED", "OUTLINE", 1)
        ellipse((ex + 4, 20, ex + 8, 29), "EYE_DARK")
        pixel(ex + 3, 20, "GLINT")
        line([(ex - 1, 16), (ex + 6, 15), (ex + 12, 16)], "OUTLINE", 1)

    poly([(29, 32), (35, 32), (32, 37)], "NOSE", "OUTLINE", 1)
    line([(32, 37), (32, 39)], "OUTLINE", 1)
    line([(32, 39), (27, 41)], "OUTLINE", 1)
    line([(32, 39), (37, 41)], "OUTLINE", 1)

    # --- whiskers: three per side --------------------------------------
    for yy, end in ((31, 25), (34, 23), (37, 26)):
        line([(20, yy), (4, end)], "WHISKER", 1)
        line([(44, yy), (60, end)], "WHISKER", 1)

    # --- collar and tag -------------------------------------------------
    d.rounded_rectangle(box((19, 39, 45, 44)), radius=2 * S, fill=C["COLLAR"], outline=C["OUTLINE"], width=2 * S)
    ellipse((29, 42, 35, 49), "GOLD", "OUTLINE", 1)
    pixel(31, 44, "WHITE")

    # --- front paws ------------------------------------------------------
    ellipse((21, 55, 31, 63), "WHITE", "OUTLINE", 1)
    ellipse((33, 55, 43, 63), "WHITE", "OUTLINE", 1)
    for tx in (24, 27, 30):
        line([(tx, 57), (tx, 62)], "GREY", 1)
    for tx in (36, 39, 42):
        line([(tx, 57), (tx, 62)], "GREY", 1)

    return img


def quantize(img):
    px = img.load()
    out = Image.new("P", (W, H))
    pal = []
    for rgb in PALETTE:
        pal.extend(rgb)
    out.putpalette(pal)
    q = out.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a < 128:
                q[x, y] = 0
                continue
            best, bestd = 0, 1 << 30
            for i, (pr, pg, pb) in enumerate(PALETTE[1:], 1):
                dd = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
                if dd < bestd:
                    best, bestd = i, dd
            q[x, y] = best
    return out


def pack(indices):
    data = []
    for y in range(H):
        for x in range(0, W, 2):
            hi = indices[x, y] & 0x0F
            lo = indices[x + 1, y] & 0x0F
            data.append((hi << 4) | lo)
    return data


def main():
    big = draw_cat()
    small = big.resize((W, H), Image.NEAREST)
    indexed = quantize(small)
    data = pack(indexed.load())

    lines = [
        "// Generated by tools/gen_boot_cat.py. Do not edit by hand.",
        "#ifndef __DEEPKIT_BOOT_CAT_H__",
        "#define __DEEPKIT_BOOT_CAT_H__",
        "#include <stdint.h>",
        "",
        "constexpr int DK_BOOT_CAT_W = %d;" % W,
        "constexpr int DK_BOOT_CAT_H = %d;" % H,
        "",
        "const uint16_t DK_BOOT_CAT_PALETTE[16] = {",
    ]
    for i, (r, g, b) in enumerate(PALETTE):
        v = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
        lines.append("    0x%04X, // %d %s" % (v, i, NAME[i]))
    lines += [
        "};",
        "",
        "// 4-bit indexed, high nibble first, 2048 bytes.",
        "const uint8_t DK_BOOT_CAT[%d] = {" % len(data),
    ]
    for i in range(0, len(data), 12):
        lines.append("    " + ", ".join("0x%02X" % v for v in data[i : i + 12]) + ",")
    lines += ["};", "", "#endif // __DEEPKIT_BOOT_CAT_H__"]
    with open(OUT_H, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    rgba = indexed.convert("RGBA")
    bg = Image.new("RGB", (W, H), (8, 8, 12))
    bg.paste(rgba, (0, 0), rgba)
    bg.save(OUT_PNG)
    print("wrote", OUT_H, "and", OUT_PNG, f"({W}x{H}, {len(data)} bytes)")


if __name__ == "__main__":
    main()
