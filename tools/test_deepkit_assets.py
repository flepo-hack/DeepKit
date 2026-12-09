#!/usr/bin/env python3
"""Check the DeepKit assets against the firmware constants.

Run: /usr/local/bin/python3 tools/test_deepkit_assets.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_icons

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The v5 boot Nyx glyph. Keep this fixed: the boot and home screens depend on
# the ear, eye and whisker positions.
CAT_ICON = [
    0x0000, 0x0808, 0x0C18, 0x1E3C, 0x1FFC, 0x3F7E, 0x280A, 0x180C,
    0x7227, 0x180C, 0x788F, 0x19CC, 0x0808, 0x0630, 0x03E0, 0x0000,
]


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
    assert gen_icons.make("cat") == CAT_ICON, "v5 boot Nyx glyph changed"

    icons_h = read("src/core/deepkit_icons_data.h")
    m = re.search(r"DK_ICON_COUNT\s*=\s*(\d+)", icons_h)
    assert m and int(m.group(1)) == len(gen_icons.ICONS)

    ui = read("src/core/deepkit_ui.cpp")
    for const in ("CAT_Y = 54", "CAPTION_Y = 96", "FOOT_Y = 120"):
        assert const in ui, const
    for needle in ("drawBootCat", "drawBrandCaption", "DK_ICON_CAT", "C_BLACK", "C_RED", '"DeepKit"', '"S3"'):
        assert needle in ui, needle
    assert "C_RED = 0xF800" in ui, "eye red is not pure red"
    assert "C_MAGENTA" not in ui and "0xFA32" not in ui, "pink HOLD accent is back"
    for old in ("pawDown", "termTick", "deepkit_cat_sprite", "TERM_COLS", "LAP_X",
                "DK_BOOT_CAT", "deepkit_boot_cat", "BOOT_SHIFT"):
        assert old not in ui, old

    theme = read("src/core/theme.h")
    assert "DEFAULT_PRICOLOR 0xE1C6" in theme, "theme primary is not DeepKit red"
    config = read("src/core/config.cpp")
    assert "priColor == 0xB81F" in config, "old purple theme is not migrated"
    assert "priColor == 0xE1C6" not in config, "red theme is being migrated away"

    preview = read("tools/deepkit_preview.py")
    for pattern in (
        r"^CAT_Y = 54$",
        r"^CAPTION_Y = 96$",
        r"^FOOT_Y = 120$",
        r"^BOOT_CAT_Y = 50$",
    ):
        assert re.search(pattern, preview, re.M), pattern
    assert "def draw_boot_cat" in preview
    assert 'icon(d, "cat"' in preview
    assert "DK_BOOT_CAT" not in preview
    assert "PRI = (230, 57, 49)" in preview, "preview accent is not red"
    assert "(189, 0, 255)" not in preview, "old purple preview accent is back"

    for path in (
        "src/core/deepkit_cat_sprite.h",
        "src/core/deepkit_boot_cat.h",
        "tools/gen_cat_sprite.py",
        "tools/gen_boot_cat.py",
    ):
        assert not os.path.exists(os.path.join(ROOT, path)), path

    print("ok: %d icons, v5 boot Nyx glyph, black cat/white eyes/red pupils, layout constants match, old sprites gone"
          % len(gen_icons.ICONS))


if __name__ == "__main__":
    main()
