#!/usr/bin/env python3
"""Checks that the generated DeepKit assets match the firmware constants.

Run: /usr/local/bin/python3 tools/test_deepkit_assets.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_icons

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
    for const in ("C_GREEN", "C_CYAN", "C_MAGENTA", "C_FUR", "HEAD_X", "TERM_COLS"):
        assert const in ui, const
    # The layout constants in the preview must match the firmware.
    preview = read("tools/deepkit_preview.py")
    for pattern in (
        r"^HEAD_X, HEAD_Y = 120, 21$",
        r"^SCR_X, SCR_Y, SCR_W, SCR_H = 66, 40, 108, 56$",
        r"^TERM_X, TERM_Y, TERM_COLS, TERM_ROWS, TERM_LH = 69, 50, 17, 5, 8$",
    ):
        assert re.search(pattern, preview, re.M), pattern

    icons_h = read("src/core/deepkit_icons_data.h")
    m = re.search(r"DK_ICON_COUNT\s*=\s*(\d+)", icons_h)
    assert m and int(m.group(1)) == len(gen_icons.ICONS)
    print("ok: %d icons, %d-byte rows, layout constants match" % (len(gen_icons.ICONS), 16))


if __name__ == "__main__":
    main()
