#!/usr/bin/env python3
"""Tests for the DeepKit boot logo: supplied image, 256-colour indexed."""
import os
import re

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets/deepkit_boot.jpg")
HEADER = os.path.join(ROOT, "src/core/deepkit_boot_logo.h")
PREVIEW = os.path.join(ROOT, "screenshots/deepkit_boot_logo.png")
W, H, Y, COLORS = 135, 181, 29, 256


def rgb565(r, g, b):
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def main():
    text = open(HEADER, encoding="utf-8").read()
    assert f"#define BOOT_LOGO_W {W}" in text
    assert f"#define BOOT_LOGO_H {H}" in text
    assert f"#define BOOT_LOGO_Y {Y}" in text

    mp = re.search(r"static const uint16_t BOOT_LOGO_PAL\[(\d+)\] PROGMEM = \{(.*?)\};", text, re.S)
    assert mp, "BOOT_LOGO_PAL missing"
    assert int(mp.group(1)) == COLORS
    pal = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{4})", mp.group(2))]
    assert len(pal) == COLORS, len(pal)

    mi = re.search(r"static const uint8_t BOOT_LOGO\[(\d+)\] PROGMEM = \{(.*?)\};", text, re.S)
    assert mi, "BOOT_LOGO index array missing"
    assert int(mi.group(1)) == W * H, (mi.group(1), W * H)
    idx = [int(x) for x in re.findall(r"\d+", mi.group(2))]
    assert len(idx) == W * H, len(idx)
    assert max(idx) < COLORS, max(idx)

    vals = [pal[i] for i in idx]

    src = Image.open(SRC).convert("RGB")
    assert src.size == (1792, 2400), src.size
    scaled = src.resize((W, H), Image.LANCZOS)
    q = scaled.quantize(colors=COLORS, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
    qpx = q.convert("RGB").load()
    expected = [rgb565(*qpx[x, y]) for y in range(H) for x in range(W)]
    assert vals == expected, "header does not match the quantised supplied image"

    # The palette must stay faithful to the supplied art: a small mean error and
    # no wildly wrong pixel (dithering can push single pixels around).
    opx = scaled.load()
    total = worst = 0
    for y in range(H):
        for x in range(W):
            r, g, b = opx[x, y]
            v = vals[y * W + x]
            e = max(abs(((v >> 11) & 0x1F) * 255 // 31 - r),
                    abs(((v >> 5) & 0x3F) * 255 // 63 - g),
                    abs((v & 0x1F) * 255 // 31 - b))
            total += e
            worst = max(worst, e)
    assert total / (W * H) < 8, total / (W * H)
    assert worst < 128, worst

    # The boot logo must have the magenta title, purple fur and white whiskers.
    def near(v, r, g, b, tol=60):
        vr, vg, vb = (v >> 11) & 0x1F, (v >> 5) & 0x3F, v & 0x1F
        return abs(vr - (r >> 3)) <= tol // 8 and abs(vg - (g >> 2)) <= tol // 4 and abs(vb - (b >> 3)) <= tol // 8

    assert any(near(v, 255, 0, 200) for v in vals), "no magenta"
    assert any(near(v, 120, 40, 180) for v in vals), "no purple"
    assert any(near(v, 255, 255, 255) for v in vals), "no white"

    # Size: the indexed form must be clearly smaller than raw RGB565.
    old = W * H * 2
    new = len(idx) + len(pal) * 2
    assert new < old - 20000, (new, old)

    prev = Image.open(PREVIEW).convert("RGB")
    assert prev.size == (W, 240), prev.size
    assert prev.getpixel((W // 2, 5)) == (0, 0, 0), "top bar"
    assert prev.getpixel((W // 2, 236)) == (0, 0, 0), "bottom bar"

    print(
        "OK: boot logo 135x181 from the supplied image; 256-colour palette exact;",
        f"mean error {total / (W * H):.2f}, worst {worst}; flash {old} -> {new} bytes",
    )


if __name__ == "__main__":
    main()
