#!/usr/bin/env python3
"""Super tests for the DeepKit boot logo: the supplied image, RGB565."""
import os
import re
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets/deepkit_boot.jpg")
HEADER = os.path.join(ROOT, "src/core/deepkit_boot_logo.h")
PREVIEW = os.path.join(ROOT, "screenshots/deepkit_boot_logo.png")
W, H, Y = 135, 181, 29


def rgb565(r, g, b):
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def main():
    text = open(HEADER, encoding="utf-8").read()
    assert f"#define BOOT_LOGO_W {W}" in text
    assert f"#define BOOT_LOGO_H {H}" in text
    assert f"#define BOOT_LOGO_Y {Y}" in text

    m = re.search(r"static const uint16_t BOOT_LOGO\[(\d+)\] PROGMEM = \{(.*?)\};", text, re.S)
    assert m, "BOOT_LOGO array missing"
    assert int(m.group(1)) == W * H, (m.group(1), W * H)
    vals = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{4})", m.group(2))]
    assert len(vals) == W * H, len(vals)

    src = Image.open(SRC).convert("RGB")
    assert src.size == (1792, 2400), src.size
    scaled = src.resize((W, H), Image.LANCZOS)
    px = scaled.load()
    expected = [rgb565(*px[x, y]) for y in range(H) for x in range(W)]
    assert vals == expected, "header does not match the supplied image"

    # The boot logo must have the magenta title, purple fur and white whiskers.
    def near(v, r, g, b, tol=60):
        vr, vg, vb = (v >> 11) & 0x1F, (v >> 5) & 0x3F, v & 0x1F
        return abs(vr - (r >> 3)) <= tol // 8 and abs(vg - (g >> 2)) <= tol // 4 and abs(vb - (b >> 3)) <= tol // 8

    assert any(near(v, 255, 0, 200) for v in vals), "no magenta"
    assert any(near(v, 120, 40, 180) for v in vals), "no purple"
    assert any(near(v, 255, 255, 255) for v in vals), "no white"

    prev = Image.open(PREVIEW).convert("RGB")
    assert prev.size == (W, 240), prev.size
    assert prev.getpixel((W // 2, 5)) == (0, 0, 0), "top bar"
    assert prev.getpixel((W // 2, 236)) == (0, 0, 0), "bottom bar"

    print("OK: boot logo 135x181 from the supplied image; RGB565 exact; magenta/purple/white present")


if __name__ == "__main__":
    main()
