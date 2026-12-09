#!/usr/bin/env python3
"""Check the new boot/home renders against the real cat asset and layout."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import deepkit_preview as dp  # noqa: E402
import gen_boot_cat  # noqa: E402

def at(img, x, y):
    return img.getpixel((dp.s(x), dp.s(y)))


def count(img, color, x0, y0, x1, y1):
    return sum(1 for x in range(x0, x1) for y in range(y0, y1) if at(img, x, y) == color)


def count_where(img, pred, x0, y0, x1, y1):
    return sum(1 for x in range(x0, x1) for y in range(y0, y1) if pred(at(img, x, y)))


def is_red(p):
    return p[0] > 200 and p[1] < 80 and p[2] < 90


def is_fur(p):
    return p[0] > 170 and p[1] > 170 and p[2] > 170


def main():
    boot = dp.boot()
    home = dp.home()
    assert boot.size == (dp.BOOT_W * dp.SS, dp.BOOT_H * dp.SS), boot.size
    assert home.size == (dp.W * dp.SS, dp.H * dp.SS), home.size

    # The cat is the bright element on both screens.
    assert count_where(boot, is_red, 35, 64, 100, 128) > 20, "boot cat has no red eyes"
    assert count_where(home, is_red, 88, 22, 152, 86) > 20, "home cat has no red eyes"
    assert count_where(boot, is_fur, 35, 64, 100, 128) > 100, "boot cat has no fur"
    assert count_where(home, is_fur, 88, 22, 152, 86) > 100, "home cat has no fur"
    assert count_where(boot, is_fur, 35, 64, 100, 128) > 30, "boot cat has no white chest"

    # The boot screen is portrait and its wordmark, subtitle and bar sit under
    # the cat. The old preview rendered this as landscape.
    assert count_where(boot, is_fur, 20, 136, 115, 153) > 20, "DEEPKIT wordmark missing"
    assert count(boot, dp.GREEN, 36, 172, 100, 176) > 10, "progress bar missing"

    # The home screen is the cat plus the small DeepKit / S3 caption and the
    # keycaps. No terminal, laptop or green code above the caption.
    assert count_where(home, is_fur, 75, 96, 165, 105) > 10, "caption missing"
    assert at(home, 135, 99) == dp.RED, "caption dot missing"
    assert count(home, dp.GREEN, 0, 0, dp.W, 90) == 0, "old green terminal still present"
    assert count(home, dp.GREEN, 0, 122, dp.W, 133) > 0, "keycaps missing"

    # The rail is still a real launcher panel.
    rail = dp.home(rail=True, rail_sel=4)
    assert at(rail, 110, 30) == dp.PANEL, "rail panel missing"
    assert at(rail, 108, 62) == dp.PANEL2, "selected rail row missing"

    # The typing sprite, generator and test must be gone.
    for path in ("src/core/deepkit_cat_sprite.h", "tools/gen_cat_sprite.py", "tools/test_cat_typing.py"):
        assert not os.path.exists(os.path.join(ROOT, path)), path
    ui = open(os.path.join(ROOT, "src/core/deepkit_ui.cpp"), encoding="utf-8").read()
    for old in ("pawDown", "termTick", "deepkit_cat_sprite", "TERM_COLS"):
        assert old not in ui, old
    for new in ("drawBootCat", "drawBrandCaption", "DK_BOOT_CAT", "\"DeepKit\"", "\"S3\""):
        assert new in ui, new

    print("ok: 135x240 boot, 240x135 home, red eyes/fur/caption/rail present, typing scene gone")


if __name__ == "__main__":
    main()
