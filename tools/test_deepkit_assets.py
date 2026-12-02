#!/usr/bin/env python3
"""Verify the generated 4-bit colour cat assets and palette."""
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
    for m in re.finditer(r"static const uint8_t (\w+)\[(\d+)\] PROGMEM = \{(.*?)\};", text, re.S):
        out[m.group(1)] = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", m.group(3))]
    return out


def parse_palette(text):
    m = re.search(r"static const uint16_t CAT_PALETTE\[16\] PROGMEM = \{(.*?)\};", text, re.S)
    return [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{4})", m.group(1))]


def decode4(bits, w=96, h=96):
    img = Image.new("P", (w, h), 0)
    img.putpalette([c for rgb in catgen.PALETTE for c in rgb])
    px = img.load()
    for row in range(h):
        for col in range(w):
            b = bits[row * (w // 2) + (col >> 1)]
            px[col, row] = (b & 0x0F) if (col & 1) else (b >> 4)
    return img


def main():
    text = open(HEADER, encoding="utf-8").read()
    arrays = parse_arrays(text)
    palette = parse_palette(text)
    assert len(palette) == 16, ("palette", len(palette))
    assert len(arrays) == len(catgen.FRAMES), (len(arrays), len(catgen.FRAMES))

    for name, src in catgen.FRAMES.items():
        assert name in arrays, "missing " + name
        bits = arrays[name]
        assert len(bits) == (catgen.OUT_W * catgen.OUT_H) // 2, (name, len(bits))
        ref = src.resize((catgen.OUT_W, catgen.OUT_H), Image.NEAREST)
        dec = decode4(bits, catgen.OUT_W, catgen.OUT_H)
        assert list(dec.getdata()) == list(ref.getdata()), "decode mismatch " + name
        assert dec.getbbox() is not None, "empty " + name

    for a, b in [
        ("CAT_WALK1", "CAT_WALK2"),
        ("CAT_PLAY1", "CAT_PLAY2"),
        ("CAT_PLAY3", "CAT_SIT"),
        ("CAT_SLEEP", "CAT_SLEEP2"),
        ("CAT_CHASE1", "CAT_CHASE2"),
    ]:
        assert arrays[a] != arrays[b], f"{a} == {b}"

    # The sitting cat must have the face colours: pink eyes, white whiskers,
    # magenta stripes and a pink nose. A blob would only be PUR/LITE.
    sit = list(catgen.FRAMES["CAT_SIT"].resize((catgen.OUT_W, catgen.OUT_H), Image.NEAREST).getdata())
    assert sit.count(catgen.PINK) > 10, "no pink eyes/nose"
    assert sit.count(catgen.LPINK) > 5, "no pale-pink eye highlight"
    assert sit.count(catgen.WHITE) > 20, "no white whiskers/highlights"
    assert sit.count(catgen.MAG) > 10, "no magenta stripes/tail tip"
    assert sit.count(catgen.PUR) > 200, "no purple body"

    print(f"OK: {len(arrays)} frames verified, 4-bit palette + face colours present")


if __name__ == "__main__":
    main()
