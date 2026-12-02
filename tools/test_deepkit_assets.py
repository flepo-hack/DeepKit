#!/usr/bin/env python3
"""Super tests for the DeepKit Nyx full-body 64x64 pixel-art frames."""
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
    assert catgen.OUT_W == 64 and catgen.OUT_H == 64
    assert len(palette) == 16, ("palette", len(palette))
    assert palette == [catgen.rgb565(c) for c in catgen.PALETTE], "palette mismatch"
    assert len(arrays) == len(catgen.FRAMES) == 18, (len(arrays), len(catgen.FRAMES))
    for name, src in catgen.FRAMES.items():
        assert name in arrays, "missing " + name
        bits = arrays[name]
        assert len(bits) == (W * H) // 2, (name, len(bits))
        ref = src.resize((W, H), Image.NEAREST)
        dec = decode4(bits)
        assert list(dec.getdata()) == list(ref.getdata()), "decode mismatch " + name
        assert dec.getbbox() is not None, "empty " + name

    # 2. No duplicate frames.
    assert len({tuple(v) for v in arrays.values()}) == 18, "duplicate frames"

    # 3. Every frame is a full-body cat: head, body, legs/paws, tail and face.
    for name, bits in arrays.items():
        img = decode4(bits)
        pts = nonzero(img)
        x0, y0, x1, y1 = bbox(img)
        assert 0 <= x0 <= x1 < W and 0 <= y0 <= y1 < H
        assert 350 <= len(pts) <= 4200, (name, len(pts))
        assert count(img, {catgen.PUR, catgen.LITE, catgen.LAV}, (8, 1, 56, 34)) > 100, "no head " + name
        assert count(img, {catgen.PUR, catgen.LITE, catgen.LAV}, (12, 30, 52, 64)) > 100, "no body " + name
        assert count(img, {catgen.PINK, catgen.LPINK, catgen.WHITE, catgen.MAG}, (0, 0, W, H)) > 5

    # 4. Sitting cat: body, two leg clusters, tail with magenta tip, face.
    sit = decode4(arrays["CAT_SIT"])
    x0, y0, x1, y1 = bbox(sit)
    assert x1 - x0 >= 48 and y1 - y0 >= 55, ("sit bbox", x1 - x0, y1 - y0)
    assert count(sit, {catgen.PUR, catgen.LITE, catgen.LAV}, (8, 1, 56, 34)) > 300, "sit head"
    assert count(sit, {catgen.PUR, catgen.LITE, catgen.LAV}, (14, 34, 50, 56)) > 200, "sit body"
    assert count(sit, {catgen.PUR, catgen.LITE, catgen.LAV, catgen.LPINK}, (14, 56, 50, 64)) > 40, "sit legs"
    assert count(sit, {catgen.LPINK}, (14, 56, 50, 64)) > 4, "sit paws"
    assert count(sit, {catgen.PUR, catgen.LITE, catgen.LAV, catgen.MAG}, (44, 20, 64, 60)) > 20, "sit tail"
    assert count(sit, {catgen.MAG}, (46, 20, 60, 34)) > 0, "tail tip"
    assert count(sit, {catgen.PINK}, (0, 0, W, H)) > 10, "pink face"
    assert count(sit, {catgen.LPINK}, (0, 0, W, H)) > 5, "pale-pink face"
    assert count(sit, {catgen.WHITE}, (0, 0, W, H)) > 20, "white whiskers"
    assert count(sit, {catgen.MAG}, (0, 0, W, H)) > 10, "magenta stripes"
    assert count(sit, {catgen.PUR}, (0, 0, W, H)) > 200, "purple fur"
    groups = clusters_at(sit, 60)
    assert len(groups) >= 2, ("leg clusters", groups)
    assert max(len(g) for g in groups) >= 3
    row = [x for x in range(W) if sit.getpixel((x, 44)) != 0]
    assert max(row) - min(row) >= 12, "body too narrow"
    head_y = [p[1] for p in nonzero(sit) if p[1] < 34]
    body_y = [p[1] for p in nonzero(sit) if 34 <= p[1] < 56]
    assert sum(head_y) / len(head_y) < sum(body_y) / len(body_y), "body not below head"
    assert max(p[1] for p in nonzero(sit)) > 56, "legs do not reach the bottom"
    area = (x1 - x0 + 1) * (y1 - y0 + 1)
    fill = len(nonzero(sit)) / area
    assert 0.20 < fill < 0.85, ("blob/empty", fill)

    # 5. Sleep: curled body, head lower, eyes closed, paws.
    sleep = decode4(arrays["CAT_SLEEP"])
    sx0, sy0, sx1, sy1 = bbox(sleep)
    assert sy1 >= 60, "sleep body not at the bottom"
    assert count(sleep, {catgen.PUR, catgen.LITE}, (10, 40, 54, 64)) > 200, "sleep body"
    assert count(sleep, {catgen.PINK, catgen.LPINK}, (18, 30, 46, 39)) == 0, "sleep eyes open"
    sleep_head_y = [p[1] for p in nonzero(sleep) if p[1] < 46]
    sit_head_y = [p[1] for p in nonzero(sit) if p[1] < 34]
    assert sum(sleep_head_y) / len(sleep_head_y) > sum(sit_head_y) / len(sit_head_y), "sleep head not lower"
    assert arrays["CAT_SLEEP"] != arrays["CAT_SLEEP2"] != arrays["CAT_SLEEP3"]

    # 6. Stretch: front legs extended left and right.
    stretch = decode4(arrays["CAT_STRETCH"])
    assert count(stretch, {catgen.PUR, catgen.LITE, catgen.LPINK}, (0, 55, 18, 64)) > 10, "left leg"
    assert count(stretch, {catgen.PUR, catgen.LITE, catgen.LPINK}, (46, 55, 64, 64)) > 10, "right leg"
    assert count(stretch, {catgen.PUR, catgen.LITE}, (8, 40, 56, 56)) > 200, "stretch body"

    # 7. Blink vs sit: no pink/pale-pink in the eye region.
    blink = decode4(arrays["CAT_BLINK"])
    assert count(blink, {catgen.PINK, catgen.LPINK}, (18, 16, 46, 28)) == 0, "blink eyes open"
    assert count(sit, {catgen.PINK, catgen.LPINK}, (18, 16, 46, 28)) > 5, "sit eyes missing"

    # 8. Walk legs alternate.
    w1 = decode4(arrays["CAT_WALK1"])
    w2 = decode4(arrays["CAT_WALK2"])
    diff = sum(1 for x in range(14, 50) for y in range(50, 64) if w1.getpixel((x, y)) != w2.getpixel((x, y)))
    assert diff > 10, ("walk legs", diff)

    # 9. Play raises a paw; groom shows a tongue.
    play = decode4(arrays["CAT_PLAY1"])
    groom = decode4(arrays["CAT_GROOM"])
    assert count(play, {catgen.LITE, catgen.LPINK}, (10, 39, 20, 44)) > 3, "play paw"
    assert count(sit, {catgen.LITE, catgen.LPINK}, (10, 39, 20, 44)) == 0, "sit has a stray paw"
    assert count(groom, {catgen.PINK}, (28, 32, 36, 38)) > 3, "groom tongue"
    assert count(sit, {catgen.PINK}, (28, 32, 36, 38)) == 0, "sit tongue"

    # 10. Pixel-dot style: <=16 palette colours, no anti-aliasing.
    for name, bits in arrays.items():
        img = decode4(bits)
        assert img.getcolors(16) is not None, "too many colours " + name
        assert all(0 <= v <= 15 for v in set(img.getdata())), "bad palette index " + name

    # 11. Distinct animation pairs.
    for a, b in [
        ("CAT_SIT", "CAT_SIT2"),
        ("CAT_WALK1", "CAT_WALK2"),
        ("CAT_PLAY1", "CAT_PLAY2"),
        ("CAT_PLAY3", "CAT_SIT"),
        ("CAT_SLEEP", "CAT_SLEEP2"),
        ("CAT_STRETCH", "CAT_STRETCH2"),
        ("CAT_GROOM", "CAT_GROOM2"),
        ("CAT_CHASE1", "CAT_CHASE2"),
    ]:
        assert arrays[a] != arrays[b], f"{a} == {b}"

    print("OK: 18 full-body 64x64 frames; body/legs/tail/face, animation and palette checks passed")


if __name__ == "__main__":
    main()
