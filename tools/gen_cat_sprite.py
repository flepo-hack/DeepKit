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
    (16, 24, 38),       # 1 outline
    (30, 48, 68),       # 2 fur dark
    (52, 80, 108),      # 3 fur
    (78, 114, 144),     # 4 fur light
    (118, 158, 184),    # 5 fur highlight
    (242, 230, 214),    # 6 cream
    (214, 196, 178),    # 7 cream shadow
    (240, 138, 168),    # 8 pink
    (192, 90, 122),     # 9 pink dark
    (125, 255, 196),    # 10 mint eye
    (18, 14, 26),       # 11 eye dark
    (255, 255, 255),    # 12 white
    (242, 193, 78),     # 13 gold
    (95, 207, 160),     # 14 mint rim
    (8, 12, 20),        # 15 shadow
]
NAME = ["TRANSPARENT", "OUTLINE", "FUR_DARK", "FUR", "FUR_LIGHT", "FUR_HI",
        "CREAM", "CREAM_SHADOW", "PINK", "PINK_DARK", "MINT", "EYE_DARK",
        "WHITE", "GOLD", "MINT_RIM", "SHADOW"]
C = {name: PALETTE[i] for i, name in enumerate(NAME)}


def draw_cat(blink=False, paw_up=False):
    """Flipper-style mascot: bold silhouette, few colours, clean face.

    Everything is drawn at 4x and reduced with NEAREST, so curves keep hard
    pixel edges instead of anti-aliased grey fringes.
    """
    S = 4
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

    # --- tail: one clean curl, no fur noise ------------------------------
    line([(46, 60), (56, 58), (61, 52), (62, 44), (58, 37)], "OUTLINE", 7)
    line([(46, 60), (56, 58), (61, 52), (62, 44), (58, 37)], "FUR_DARK", 5)
    line([(48, 58), (57, 55), (60, 50), (60, 45), (58, 40)], "FUR", 2)

    # --- body: one rounded silhouette, cream chest ----------------------
    ellipse((18, 28, 52, 64), "FUR", "OUTLINE", 2)
    ellipse((34, 43, 53, 64), "FUR_DARK")
    ellipse((23, 34, 37, 56), "CREAM")
    ellipse((24, 48, 36, 59), "CREAM_SHADOW")

    # --- head and ears ---------------------------------------------------
    ellipse((13, 5, 45, 33), "FUR", "OUTLINE", 2)
    ellipse((15, 7, 33, 26), "FUR_LIGHT")
    poly([(14, 15), (17, 1), (29, 10)], "FUR", "OUTLINE", 2)
    poly([(31, 10), (42, 1), (45, 15)], "FUR", "OUTLINE", 2)
    poly([(18, 12), (20, 5), (25, 10)], "PINK", "PINK_DARK", 1)
    poly([(34, 10), (39, 5), (41, 12)], "PINK", "PINK_DARK", 1)

    # --- muzzle, eyes, nose ---------------------------------------------
    ellipse((19, 22, 39, 33), "CREAM")
    ellipse((21, 28, 33, 33), "CREAM_SHADOW")
    if blink:
        line([(18, 20), (22, 23), (25, 23), (27, 20)], "OUTLINE", 2)
        line([(31, 20), (34, 23), (37, 23), (39, 20)], "OUTLINE", 2)
    else:
        for ex in (18, 31):
            ellipse((ex, 14, ex + 8, 24), "WHITE", "OUTLINE", 1)
            ellipse((ex + 2, 15, ex + 6, 23), "MINT")
            ellipse((ex + 3, 16, ex + 5, 22), "EYE_DARK")
            pixel(ex + 2, 16, "WHITE")
            line([(ex - 1, 13), (ex + 4, 12), (ex + 8, 13)], "OUTLINE", 1)
    poly([(26, 24), (30, 24), (28, 27)], "PINK", "OUTLINE", 1)
    line([(28, 27), (25, 29)], "OUTLINE", 1)
    line([(28, 27), (31, 29)], "OUTLINE", 1)

    # --- whiskers: two per side, foreshortened on the screen side -------
    for yy, end in ((23, 18), (26, 22), (29, 26)):
        line([(19, yy), (13, end)], "CREAM", 1)
        line([(39, yy), (46, end)], "CREAM", 1)

    # --- front legs and paws --------------------------------------------
    poly([(27, 45), (35, 45), (36, 58), (34, 63), (27, 63), (24, 58)], "FUR", "OUTLINE", 2)
    ellipse((25, 57, 37, 64), "CREAM", "OUTLINE", 2)
    for tx in (28, 31, 34):
        line([(tx, 59), (tx, 63)], "OUTLINE", 1)

    if paw_up:
        poly([(18, 42), (22, 42), (18, 48), (13, 54), (12, 52), (15, 46)],
             "FUR_LIGHT", "OUTLINE", 2)
        ellipse((12, 49, 24, 58), "CREAM", "OUTLINE", 2)
        for tx in (14, 17, 20):
            line([(tx, 51), (tx, 54)], "OUTLINE", 1)
    else:
        poly([(18, 42), (22, 42), (18, 48), (13, 56), (12, 60), (14, 60), (17, 50)],
             "FUR_LIGHT", "OUTLINE", 2)
        ellipse((0, 57, 16, 64), "CREAM", "OUTLINE", 2)
        for tx in (3, 6, 9, 12, 15):
            line([(tx, 60), (tx, 63)], "OUTLINE", 1)

    # --- collar and tag --------------------------------------------------
    d.rounded_rectangle(
        box((21, 32, 41, 36)),
        radius=2 * S,
        fill=C["PINK"],
        outline=C["PINK_DARK"],
        width=max(1, S),
    )
    d.rectangle(box((29, 35, 33, 39)), fill=C["GOLD"], outline=C["OUTLINE"], width=max(1, S))

    # --- one mint rim light, one fur highlight --------------------------
    line([(12, 12), (12, 26)], "MINT_RIM", 1)
    line([(14, 7), (17, 4)], "MINT_RIM", 1)
    line([(20, 8), (24, 7)], "FUR_HI", 1)
    line([(38, 48), (42, 50)], "FUR_HI", 1)

    return img.resize((W, H), Image.NEAREST)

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
