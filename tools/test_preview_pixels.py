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

    # The v5 boot Nyx glyph is a black cat with a white outline and black eyes.
    assert count(boot, dp.BLACK, 30, 12, 105, 88) > 100, "boot cat is not black"
    assert count(home, dp.BLACK, 82, 16, 158, 92) > 100, "home cat is not black"
    assert count_where(boot, is_white, 30, 12, 105, 88) > 30, "boot cat has no white outline"
    assert count_where(home, is_white, 82, 16, 158, 92) > 30, "home cat has no white outline"
    assert count_where(boot, is_red, 30, 12, 105, 88) == 0, "boot cat still has red eyes"
    assert count_where(home, is_red, 82, 16, 158, 92) == 0, "home cat still has red eyes"

    # The old wide-set eye holes are filled black; no white shows through.
    assert count(boot, dp.BLACK, 46, 41, 52, 47) > 10, "boot eye hole is not black"
    assert count(home, dp.BLACK, 99, 45, 105, 51) > 10, "home eye hole is not black"
    assert count_where(boot, is_white, 47, 42, 51, 46) == 0, "boot eye hole shows white"
    assert count_where(home, is_white, 100, 46, 104, 50) == 0, "home eye hole shows white"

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

    print("ok: 135x240 boot, 240x135 home, v5 black Nyx/black eyes/white outline, caption/rail present")


if __name__ == "__main__":
    main()
