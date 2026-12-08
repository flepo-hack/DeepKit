#!/usr/bin/env python3
"""Render the flat home preview and check its pixels and paw motion."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import deepkit_preview as dp  # noqa: E402


def main():
    img = dp.home(8)
    px = img.load()

    def at(x, y):
        return px[dp.s(x), dp.s(y)]

    assert at(dp.SCR_X - 1, dp.SCR_Y - 1) == dp.GREEN_DIM, "screen corner"
    assert at(dp.SCR_X + 2, dp.SCR_Y + 10) == dp.SCREEN, "screen interior"
    assert at(dp.SCR_X + 2, dp.SCR_Y - 2) != dp.SCREEN, "screen outside"
    assert at(dp.BASE_X + 8, dp.BASE_Y + 1) == dp.DESK2, "keyboard slab"

    cream_rgb = dp.cat_sprite.C["CREAM"]
    cream = 0
    for x in range(dp.CAT_X, dp.CAT_X + 32):
        for y in range(97, 105):
            if at(x, y) == cream_rgb:
                cream += 1
    assert cream >= 20, "Nyx paw is not on the keyboard (cream=%d)" % cream

    def cat_cream(image):
        return sum(
            1
            for x in range(dp.CAT_X * dp.SS, (dp.CAT_X + 64) * dp.SS)
            for y in range(dp.CAT_Y * dp.SS, (dp.CAT_Y + 64) * dp.SS)
            if image.getpixel((x, y)) == cream_rgb
        )

    down = cat_cream(dp.home(8))
    up = cat_cream(dp.home(9))
    assert down != up, "preview cat frames do not move the paw"

    print(
        "ok: flat screen, keyboard slab, %d paw pixels and moving cat frames"
        % cream
    )


if __name__ == "__main__":
    main()
