#!/usr/bin/env python3
"""Super tests for the DeepKit Nyx side-view 64x64 pixel-art frames."""
import os
import re
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gen_deepkit_cat as catgen  # noqa: E402

HEADER = os.path.join(ROOT, "src/core/deepkit_cat_assets.h")
W = H = 64


def parse_arrays(text):
    out = {}
    for m in re.finditer(r"static const uint8_t (\w+)\[(\d+)\] PROGMEM = \{(.*?)\};", text, re.S):
        out[m.group(1)] = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", m.group(3))]
    return out


def parse_palette(text):
    m = re.search(r"static const uint16_t CAT_PALETTE\[16\] PROGMEM = \{(.*?)\};", text, re.S)
    return [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{4})", m.group(1))]


def decode4(bits, w=W, h=H):
    img = Image.new("P", (w, h), 0)
    img.putpalette([c for rgb in catgen.PALETTE for c in rgb])
    px = img.load()
    for row in range(h):
        for col in range(w):
            b = bits[row * (w // 2) + (col >> 1)]
            px[col, row] = (b & 0x0F) if (col & 1) else (b >> 4)
    return img


def nonzero(img):
    px = img.load()
    return {(x, y) for y in range(H) for x in range(W) if px[x, y] != 0}


def count(img, idxs, box=None):
    px = img.load()
    x0, y0, x1, y1 = box or (0, 0, W, H)
    return sum(1 for y in range(y0, y1) for x in range(x0, x1) if px[x, y] in idxs)


def bbox(img):
    pts = nonzero(img)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def clusters_at(img, y):
    px = img.load()
    cols = [x for x in range(W) if px[x, y] != 0]
    groups = []
    for x in cols:
        if groups and x == groups[-1][-1] + 1:
            groups[-1].append(x)
        else:
            groups.append([x])
    return groups


def main():
    text = open(HEADER, encoding="utf-8").read()
    arrays = parse_arrays(text)
    palette = parse_palette(text)

    # 1. Dimensions, palette, packing and round-trip.
    assert "#define DEEPKIT_CAT_W 64" in text
    assert "#define DEEPKIT_CAT_H 64" in text
    assert catgen.W == catgen.H == 64
    assert len(palette) == 16
    assert palette == [catgen.rgb565(c) for c in catgen.PALETTE]
    assert len(arrays) == len(catgen.FRAMES) == 6, (len(arrays), len(catgen.FRAMES))
    for name, src in catgen.FRAMES.items():
        bits = arrays[name]
        assert len(bits) == (W * H) // 2, (name, len(bits))
        dec = decode4(bits)
        assert list(dec.getdata()) == list(src.getdata()), "decode mismatch " + name

    # 2. No duplicate frames.
    assert len({tuple(v) for v in arrays.values()}) == 6

    # 3. Side view: head on the right, tail on the left, body and legs.
    sit = decode4(arrays["CAT_SIT"])
    pts = nonzero(sit)
    head = [(x, y) for x, y in pts if x >= 38 and y <= 40]
    body = [(x, y) for x, y in pts if 14 <= x <= 46 and 32 <= y <= 52]
    tail = [(x, y) for x, y in pts if x < 18]
    assert head and body and tail, "side view regions missing"
    assert sum(x for x, _ in head) / len(head) > sum(x for x, _ in body) / len(body), "head not on the right"
    assert count(sit, {catgen.MAG}, (0, 10, 18, 42)) > 0, "no magenta tail tip"
    assert count(sit, {catgen.PUR, catgen.LITE}, (14, 32, 46, 52)) > 200, "no body"
    assert count(sit, {catgen.PUR, catgen.LITE, catgen.LPINK}, (14, 50, 50, 64)) > 40, "no legs"
    assert len(clusters_at(sit, 55)) >= 2, "sit legs"

    # 4. Face: one side eye, pink nose, white whiskers.
    assert count(sit, {catgen.PINK, catgen.LPINK}, (48, 26, 56, 33)) > 3, "no side eye"
    assert count(sit, {catgen.PINK}, (54, 33, 60, 36)) > 0, "no nose"
    assert count(sit, {catgen.WHITE}, (58, 30, 64, 43)) > 3, "no whiskers"
    assert count(sit, {catgen.PUR}, (0, 0, W, H)) > 200, "no purple fur"
    assert count(sit, {catgen.MAG}, (0, 0, W, H)) > 10, "no stripes"
    assert count(sit, {catgen.PINK}, (0, 0, W, H)) > 5, "no pink"
    assert count(sit, {catgen.LPINK}, (0, 0, W, H)) > 5, "no pale pink"

    # 5. Walk: four legs and alternating phases.
    w1 = decode4(arrays["CAT_WALK1"])
    w2 = decode4(arrays["CAT_WALK2"])
    assert len(clusters_at(w1, 55)) >= 4, "walk legs"
    diff = sum(1 for x in range(14, 50) for y in range(48, 64) if w1.getpixel((x, y)) != w2.getpixel((x, y)))
    assert diff > 10, ("walk legs", diff)

    # 6. Blink: no pink eye; sit has one.
    blink = decode4(arrays["CAT_BLINK"])
    assert count(blink, {catgen.PINK, catgen.LPINK}, (48, 26, 56, 33)) == 0, "blink eye open"
    assert count(sit, {catgen.PINK, catgen.LPINK}, (48, 26, 56, 33)) > 3, "sit eye missing"

    # 7. Play: raised paw.
    play = decode4(arrays["CAT_PLAY"])
    assert count(play, {catgen.LPINK}, (46, 36, 52, 42)) > 3, "play paw"
    assert count(sit, {catgen.LPINK}, (46, 36, 52, 42)) == 0, "sit stray paw"

    # 8. Sleep: curled, lower, eyes closed.
    sleep = decode4(arrays["CAT_SLEEP"])
    sx0, sy0, sx1, sy1 = bbox(sleep)
    assert sy1 >= 58, "sleep not at the bottom"
    assert count(sleep, {catgen.PUR, catgen.LITE}, (10, 40, 50, 64)) > 200, "sleep body"
    assert count(sleep, {catgen.PINK, catgen.LPINK}, (48, 40, 56, 47)) == 0, "sleep eye open"
    sit_head_y = [y for x, y in nonzero(sit) if x >= 38 and y <= 40]
    sleep_head_y = [y for x, y in nonzero(sleep) if x >= 34 and y >= 34]
    assert sum(sleep_head_y) / len(sleep_head_y) > sum(sit_head_y) / len(sit_head_y), "sleep head not lower"

    # 9. Pixel-dot style.
    for name, bits in arrays.items():
        img = decode4(bits)
        assert img.getcolors(16) is not None, "too many colours " + name
        assert all(0 <= v <= 15 for v in set(img.getdata())), "bad palette index " + name
        assert 350 <= len(nonzero(img)) <= 4200, (name, len(nonzero(img)))

    # 10. Distinct animation pairs.
    for a, b in [
        ("CAT_SIT", "CAT_BLINK"),
        ("CAT_WALK1", "CAT_WALK2"),
        ("CAT_SLEEP", "CAT_SIT"),
        ("CAT_PLAY", "CAT_SIT"),
    ]:
        assert arrays[a] != arrays[b], f"{a} == {b}"

    print("OK: 6 side-view 64x64 frames; body/legs/tail/face, walk, blink, play, sleep and palette checks passed")


if __name__ == "__main__":
    main()
