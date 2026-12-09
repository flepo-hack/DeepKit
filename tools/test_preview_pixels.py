#!/usr/bin/env python3
"""Check the v5 boot Nyx renders against the real icon and layout."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import deepkit_preview as dp  # noqa: E402


def at(img, x, y):
    return img.getpixel((dp.s(x), dp.s(y)))


def count(img, color, x0, y0, x1, y1):
    return sum(1 for x in range(x0, x1) for y in range(y0, y1) if at(img, x, y) == color)


def count_where(img, pred, x0, y0, x1, y1):
    return sum(1 for x in range(x0, x1) for y in range(y0, y1) if pred(at(img, x, y)))


def is_red(p):
    return p[0] > 200 and p[1] < 100 and p[2] < 100


def is_white(p):
    return p[0] > 200 and p[1] > 200 and p[2] > 200


def main():
    boot = dp.boot()
    home = dp.home()
    assert boot.size == (dp.BOOT_W * dp.SS, dp.BOOT_H * dp.SS), boot.size
    assert home.size == (dp.W * dp.SS, dp.H * dp.SS), home.size

    # The v5 boot Nyx glyph is a black cat with a white outline, white eyes and red pupils.
    assert count(boot, dp.BLACK, 30, 12, 105, 88) > 100, "boot cat is not black"
    assert count(home, dp.BLACK, 82, 16, 158, 92) > 100, "home cat is not black"
    assert count_where(boot, is_white, 30, 12, 105, 88) > 30, "boot cat has no white outline"
    assert count_where(home, is_white, 82, 16, 158, 92) > 30, "home cat has no white outline"
    assert count_where(boot, is_red, 42, 38, 96, 50) > 4, "boot cat has no red pupils"
    assert count_where(home, is_red, 95, 42, 150, 54) > 4, "home cat has no red pupils"

    def assert_centered(img, cx, y0, y1):
        xs = [x for x in range(cx - 45, cx + 45) for y in range(y0, y1) if is_red(at(img, x, y))]
        left = [x for x in xs if x < cx]
        right = [x for x in xs if x > cx]
        assert left and right, (cx, len(left), len(right))
        mid = ((min(left) + max(left)) / 2 + (min(right) + max(right)) / 2) / 2
        assert abs(mid - cx) <= 2, (mid, cx, min(left), max(left), min(right), max(right))

    assert_centered(boot, dp.BOOT_W // 2, 35, 55)
    assert_centered(home, dp.W // 2, 38, 60)

    # Boot screen: portrait, wordmark/subtitle/bar sit under the cat.
    assert count_where(boot, is_white, 20, 88, 115, 106) > 20, "DEEPKIT wordmark missing"
    assert count(boot, dp.GREEN, 36, 127, 100, 130) > 10, "progress bar missing"

    # Home: cat plus the small DeepKit / S3 caption and keycaps.
    assert count_where(home, is_white, 75, 96, 165, 105) > 10, "caption missing"
    assert at(home, 135, 99) == dp.RED, "caption dot missing"
    assert count(home, dp.GREEN, 0, 0, dp.W, 90) == 0, "old green terminal still present"
    assert count(home, dp.GREEN, 0, 122, dp.W, 133) > 0, "keycaps missing"

    # The rail is still a real launcher panel.
    rail = dp.home(rail=True, rail_sel=4)
    assert at(rail, 110, 30) == dp.PANEL, "rail panel missing"
    assert at(rail, 108, 62) == dp.PANEL2, "selected rail row missing"

    # The typing sprite/generator/test and the 4-bit boot sprite must be gone.
    for path in (
        "src/core/deepkit_cat_sprite.h",
        "src/core/deepkit_boot_cat.h",
        "tools/gen_cat_sprite.py",
        "tools/gen_boot_cat.py",
        "tools/test_cat_typing.py",
    ):
        assert not os.path.exists(os.path.join(ROOT, path)), path
    ui = open(os.path.join(ROOT, "src/core/deepkit_ui.cpp"), encoding="utf-8").read()
    for old in ("pawDown", "termTick", "deepkit_cat_sprite", "TERM_COLS", "DK_BOOT_CAT", "BOOT_SHIFT"):
        assert old not in ui, old
    for new in ("drawBootCat", "drawBrandCaption", "DK_ICON_CAT", "C_BLACK", "C_RED", '"DeepKit"', '"S3"'):
        assert new in ui, new

    print("ok: 135x240 boot, 240x135 home, v5 black Nyx/white eyes/red pupils/white outline, caption/rail present")


if __name__ == "__main__":
    main()
