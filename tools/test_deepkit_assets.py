#!/usr/bin/env python3
"""Verify the generated pixel-art cat assets and the MSB-first decoder."""
import os
import re
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gen_deepkit_cat as catgen  # noqa: E402

HEADER = os.path.join(ROOT, "src/core/deepkit_cat_assets.h")


def parse_arrays(text):
    out = {}
    for m in re.finditer(r"static const unsigned char (\w+)\[\] PROGMEM = \{(.*?)\};", text, re.S):
        out[m.group(1)] = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", m.group(2))]
    return out


def decode_msb(bits, w=64, h=64):
    img = Image.new("1", (w, h), 0)
    px = img.load()
    bytes_per_row = (w + 7) // 8
    for row in range(h):
        for col in range(w):
            if bits[row * bytes_per_row + (col >> 3)] & (0x80 >> (col & 7)):
                px[col, row] = 1
    return img


def main():
    arrays = parse_arrays(open(HEADER, encoding="utf-8").read())
    assert len(arrays) == len(catgen.FRAMES), (len(arrays), len(catgen.FRAMES))

    for name, src in catgen.FRAMES.items():
        assert name in arrays, "missing " + name
        bits = arrays[name]
        assert len(bits) == (64 * 64) // 8, (name, len(bits))
        ref = src.resize((64, 64), Image.NEAREST).convert("1")
        dec = decode_msb(bits)
        assert dec.tobytes() == ref.tobytes(), "decode mismatch " + name
        # every frame must actually contain pixels
        assert dec.getbbox() is not None, "empty " + name

    # Distinct poses must not be identical.
    for a, b in [
        ("CAT_WALK1", "CAT_WALK2"),
        ("CAT_PLAY1", "CAT_PLAY2"),
        ("CAT_PLAY3", "CAT_SIT"),
        ("CAT_SLEEP", "CAT_SLEEP2"),
    ]:
        assert arrays[a] != arrays[b], f"{a} == {b}"

    # Face holes: the sitting cat must have transparent eye/mouth pixels
    # surrounded by silhouette. These are what make it a cat, not a blob.
    sit = decode_msb(arrays["CAT_SIT"]).convert("L")
    for ex, ey in [(15, 17), (25, 17)]:  # upscaled 2x from the 32x32 design
        assert sit.getpixel((ex, ey)) == 0, f"eye not transparent at {ex},{ey}"
        assert sit.getpixel((ex, ey - 3)) == 255, f"no silhouette above eye {ex},{ey}"
        assert sit.getpixel((ex, ey + 3)) == 255, f"no silhouette below eye {ex},{ey}"
    assert sit.getpixel((19, 27)) == 0, "mouth not transparent"
    assert sit.getpixel((19, 30)) == 255, "no silhouette below mouth"

    print(f"OK: {len(arrays)} frames verified, face holes present in CAT_SIT")


if __name__ == "__main__":
    main()
