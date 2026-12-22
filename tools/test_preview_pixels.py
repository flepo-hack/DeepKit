#!/usr/bin/env python3
"""Check the Nyx home, boot, rail, menu and deep-sleep renders.

Needs Pillow (the preview itself uses it).
"""
import inspect
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import deepkit_preview as dp  # noqa: E402
import gen_nyx  # noqa: E402


def at(img, x, y):
    return img.getpixel((dp.s(x), dp.s(y)))


def count(img, color, x0, y0, x1, y1):
    return sum(1 for x in range(x0, x1) for y in range(y0, y1) if at(img, x, y) == color)


def main():
    boot = dp.boot()
    home = dp.home()
    rail = dp.home(rail=True, rail_sel=4)
    sleep = dp.deep_sleep()
    grid = dp.grid_menu(["Wireless", "IR Remote", "Files", "Hardware", "Nyx", "System"], 4)

    assert boot.size == (dp.BOOT_W * dp.SS, dp.BOOT_H * dp.SS), boot.size
    assert home.size == (dp.W * dp.SS, dp.H * dp.SS), home.size

    white = dp.C_WHITE
    black = (0, 0, 0)
    alert = dp.C_ALERT

    # --- Home: static black cat head with white outline and angry eyes -------
    assert "frame" not in inspect.signature(dp.home).parameters, "home is still animated"
    cat = (67, 4, 174, 96)
    assert count(home, black, *cat) > 5000, "home Nyx is not black"
    assert count(home, white, *cat) > 1200, "home Nyx has no white outline"
    # Slanted eyes sit below the ear line in the upper half of the face.
    eye_box = (94, 49, 145, 64)
    assert count(home, white, *eye_box) > 60, "angry eyes missing"
    assert count(home, black, 108, 34, 133, 48) > 100, "forehead fill missing"
    # The old animated extras must not exist.
    assert count(home, alert, 60, 2, 180, 98) == 0, "red collar/hearts still in the cat"

    # --- HUD: clock top-left, battery top-right ------------------------------
    assert count(home, white, 4, 1, 48, 12) > 4, "HUD clock missing"
    assert count(home, dp.C_ACCENT, 212, 4, 234, 12) > 5, "battery bar missing"
    assert count(home, white, 184, 2, 212, 12) > 2, "battery % missing"

    # --- Caption and footer ---------------------------------------------------
    assert count(home, white, 80, 100, 160, 111) > 8, "caption missing"
    assert at(home, 134, 104) == dp.C_PINK, "caption dot missing"
    assert count(home, dp.C_ACCENT, 0, 121, 120, 134) > 2, "keycaps missing"
    # Default lilac/pink theme: no pure red on the home scene (red is kept for
    # the low-battery alert only) and pink accents are visible.
    assert count(home, alert, 0, 0, dp.W, dp.H) == 0, "red accent still on the home screen"
    assert count(home, dp.C_PINK, 0, 0, dp.W, dp.H) > 5, "pink accent missing from the home screen"

    # --- Boot screen (portrait 135x240) --------------------------------------
    bcat = (14, 12, 121, 104)
    assert count(boot, black, *bcat) > 5000, "boot Nyx is not black"
    assert count(boot, white, *bcat) > 1200, "boot Nyx has no white outline"
    assert count(boot, alert, *bcat) == 0, "boot Nyx has unexpected red"
    assert count(boot, white, 8, 110, 127, 131) > 20, "DEEPKIT wordmark missing"
    assert count(boot, dp.C_ACCENT, 36, 163, 100, 166) > 10, "progress bar missing"
    assert count(boot, alert, 0, 0, dp.BOOT_W, dp.BOOT_H) == 0, "boot screen still uses red"

    # --- Deep sleep: only the centered 2x static cat, no text at all ----------
    scat = (84, 36, 156, 98)
    assert count(sleep, black, *scat) > 2000, "deep-sleep Nyx is not black"
    assert count(sleep, white, *scat) > 500, "deep-sleep Nyx has no outline"
    assert count(sleep, white, 0, 0, dp.W, dp.H) == count(sleep, white, *scat), "unexpected white outside Nyx"
    for col in (dp.C_DIM, dp.C_DIM2, dp.C_ACCENT, dp.C_ACCENT_DIM, dp.C_PINK, dp.C_ALERT):
        assert count(sleep, col, 0, 0, dp.W, dp.H) == 0, "deep-sleep screen still draws text"
    assert count(sleep, dp.PRI, 0, 0, dp.W, dp.H) == 0

    # --- Rail, grid and menus -------------------------------------------------
    assert at(rail, 110, 30) == dp.PANEL, "rail panel missing"
    assert at(rail, 108, 62) == dp.PANEL2, "selected rail row missing"
    assert count(grid, dp.PRI, 0, 0, dp.W, dp.H) > 40, "grid accent missing"
    list_img = dp.list_menu("System", ["Clock", "Brightness", "Web UI"], 1)
    assert count(list_img, dp.PRI, 0, 14, dp.W, dp.H) > 20
    # Menus, grid, rail, carousel and dialog follow the lilac theme too: no
    # pure red anywhere and pink accents on the idle grid icons.
    for name, img in (
        ("rail", rail), ("grid", grid), ("list", list_img),
        ("carousel", dp.carousel("System", ["Clock", "Brightness", "Web UI"], 1)),
        ("dialog", dp.dialog("Power", "Power Off Device?", ("No", "Yes"))),
    ):
        assert count(img, dp.ALERT, 0, 0, dp.W, dp.H) == 0, "red accent still in " + name
    assert count(grid, dp.C_PINK, 0, 0, dp.W, dp.H) > 40, "pink grid icons missing"

    # --- Saved screenshots exist, removed ones are gone -----------------------
    for name in ("deepkit_boot", "deepkit_home", "deepkit_rail", "deepkit_grid",
                 "deepkit_list", "deepkit_carousel", "deepkit_dialog",
                 "deepkit_deep_sleep", "deepkit_nyx", "deepkit_boot_review",
                 "deepkit_all_menus"):
        assert os.path.exists(os.path.join(dp.OUT, name + ".png")), name
    for name in ("deepkit_boot_cat", "deepkit_home_purr", "deepkit_home_nap", "deepkit_nyx_frames"):
        assert not os.path.exists(os.path.join(dp.OUT, name + ".png")), name

    ui = open(os.path.join(ROOT, "src/core/deepkit_ui.cpp"), encoding="utf-8").read()
    for old in ("drawBootCat", "pawDown", "termTick", "deepkit_cat_sprite", "TERM_COLS",
                "DK_BOOT_CAT", "DK_NYX_HAPPY", "DK_NYX_SLEEP", "DK_NYX_BLINK", "DK_NYX_IDLE",
                "PURR_MS", "NAP_AFTER_MS", "redrawNyx"):
        assert old not in ui, old
    for new in ("dkNyxDraw", "drawNyx", "HUD_REFRESH_MS = 500", "C_ACCENT = 0xE4BF",
                "C_PINK = 0xFCFC", '"DeepKit"', '"S3"'):
        assert new in ui, new
    assert "M5 or Side = sleep now" not in ui

    assert (gen_nyx.W, gen_nyx.H) == (35, 30)
    assert len(gen_nyx.make()) == 30
    print("ok: static Nyx home/boot/rail/menu/deep-sleep renders, HUD, caption and constants match")


if __name__ == "__main__":
    main()
