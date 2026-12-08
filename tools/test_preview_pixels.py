#!/usr/bin/env python3
"""Render the home preview and check the perspective at pixel level."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import deepkit_preview as dp  # noqa: E402


def main():
    assert dp.screen_top_at(dp.SCR_LX + 2) == 44
    assert dp.screen_top_at(dp.SCR_RX) == 45
    assert dp.screen_bottom_at(dp.SCR_RX) == 96
    assert dp.base_top_at(dp.CAT_X + 1) == 97
    assert dp.base_bottom_at(dp.CAT_X + 1) == 105
    assert dp.lap_top_at(dp.LAP_RX) == 40
    assert dp.lap_bottom_at(dp.LAP_RX) == 102

    img = dp.home(8)
    px = img.load()
    def at(x, y):
        return px[dp.s(x), dp.s(y)]

    assert at(dp.SCR_LX, dp.SCR_LTY) == dp.GREEN_DIM, "far-left screen corner"
    assert at(dp.SCR_RX, dp.SCR_RBY) == dp.GREEN_DIM, "near-right screen corner"
    assert at(dp.SCR_RX - 2, dp.SCR_RTY + 12) == dp.SCREEN, "screen interior"

    assert at(dp.SCR_LX + 2, dp.SCR_LTY - 2) != dp.SCREEN, "far-top outside screen"
    assert at(dp.SCR_RX - 2, dp.SCR_RTY - 2) != dp.SCREEN, "near-top outside screen"

    for x in (dp.BASE_LX + 8, dp.BASE_LX + 80):
        y = dp.base_top_at(x) + 1
        assert at(x, y) == dp.DESK2, "keyboard slab at x=%d" % x

    cream_rgb = dp.cat_sprite.C["CREAM"]
    cream = 0
    for x in range(dp.CAT_X, dp.CAT_X + 32):
        for y in range(98, 106):
            if at(x, y) == cream_rgb:
                cream += 1
    assert cream >= 20, "Nyx paw is not on the near keyboard (cream=%d)" % cream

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
        "ok: preview corners, tilted top edge, keyboard slab and %d paw pixels"
        % cream
    )


if __name__ == "__main__":
    main()
