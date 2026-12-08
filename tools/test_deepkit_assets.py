#!/usr/bin/env python3
"""Checks that the generated DeepKit assets match the firmware constants.

Run: /usr/local/bin/python3 tools/test_deepkit_assets.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_icons
import gen_cat_sprite

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def main():
    data_cpp = read("src/core/deepkit_icons_data.cpp")
    entries = data_cpp.count("{ //")
    assert entries == len(gen_icons.ICONS), (entries, len(gen_icons.ICONS))
    for name in gen_icons.ICONS:
        rows = gen_icons.make(name)
        assert len(rows) == 16, name
        assert all(0 <= r <= 0xFFFF for r in rows), name

    ui = read("src/core/deepkit_ui.cpp")
    for const in ("C_GREEN", "C_CYAN", "C_MAGENTA", "CAT_X", "CAT_CLEAR_X", "TERM_COLS"):
        assert const in ui, const
    # The layout constants in the preview must match the firmware.
    preview = read("tools/deepkit_preview.py")
    for pattern in (
        r"^CAT_X, CAT_Y = 165, 41$",
        r"^SCR_LX, SCR_RX = 68, 174$",
        r"^SCR_LTY, SCR_RTY = 44, 45$",
        r"^SCR_LBY, SCR_RBY = 94, 96$",
        r"^TERM_X, TERM_Y, TERM_COLS, TERM_ROWS, TERM_LH = 69, 53, 17, 5, 8$",
        r"^BASE_LX, BASE_RX = 52, 200$",
        r"^BASE_LTY, BASE_RTY = 96, 98$",
        r"^BASE_LBY, BASE_RBY = 102, 106$",
        r"^LAP_LX, LAP_RX = 62, 178$",
        r"^LAP_LTY, LAP_RTY = 38, 40$",
        r"^LAP_LBY, LAP_RBY = 98, 102$",
    ):
        assert re.search(pattern, preview, re.M), pattern

    icons_h = read("src/core/deepkit_icons_data.h")
    m = re.search(r"DK_ICON_COUNT\s*=\s*(\d+)", icons_h)
    assert m and int(m.group(1)) == len(gen_icons.ICONS)

    sprite = read("src/core/deepkit_cat_sprite.h")
    assert "constexpr int DK_CAT_W = 64;" in sprite
    assert "constexpr int DK_CAT_H = 64;" in sprite
    assert "constexpr int DK_CAT_FRAMES = 4;" in sprite
    assert "const uint16_t DK_CAT_PALETTE[16]" in sprite
    for frame in range(4):
        assert "const uint8_t DK_CAT_FRAME_%d[2048]" % frame in sprite, frame

    # The cat sits at x=165. Its head, whiskers, arm and rim light must stop at
    # the screen edge (global x=174), while the near paw must land on the keys.
    cat_x = 165
    screen_right = 174
    down = gen_cat_sprite.draw_cat(blink=False, paw_up=False)
    up = gen_cat_sprite.draw_cat(blink=False, paw_up=True)
    for img, label in ((down, "paw down"), (up, "paw up")):
        for ly in range(0, 57):
            for lx in range(0, screen_right - cat_x + 1):
                assert img.getpixel((lx, ly))[3] == 0, (label, lx, ly)
    cream = (*gen_cat_sprite.C["CREAM"], 255)

    def cream_on_keys(img):
        return sum(
            1
            for ly in range(58, 63)
            for lx in range(0, 30)
            if img.getpixel((lx, ly)) == cream
        )

    down_keys = cream_on_keys(down)
    up_keys = cream_on_keys(up)
    assert down_keys > up_keys, (down_keys, up_keys)
    print("ok: %d icons, %d-byte rows, 4 cat frames, paw on keys (%d/%d), no screen overlap, layout constants match"
          % (len(gen_icons.ICONS), 16, down_keys, up_keys))


if __name__ == "__main__":
    main()
