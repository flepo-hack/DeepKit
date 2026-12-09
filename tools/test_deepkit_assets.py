#!/usr/bin/env python3
"""Check the generated DeepKit assets against the firmware constants.

Run: /usr/local/bin/python3 tools/test_deepkit_assets.py
"""
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_boot_cat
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

    icons_h = read("src/core/deepkit_icons_data.h")
    m = re.search(r"DK_ICON_COUNT\s*=\s*(\d+)", icons_h)
    assert m and int(m.group(1)) == len(gen_icons.ICONS)

    # The boot cat header must be exactly what the generator produces.
    header = read("src/core/deepkit_boot_cat.h")
    assert "DK_BOOT_CAT_W = 64" in header
    assert "DK_BOOT_CAT_H = 64" in header
    assert "const uint16_t DK_BOOT_CAT_PALETTE[16]" in header
    m = re.search(r"const uint8_t DK_BOOT_CAT\[(\d+)\] = \{(.*?)\};", header, re.S)
    assert m, "DK_BOOT_CAT array missing"
    assert int(m.group(1)) == 2048, m.group(1)
    got_data = [int(v, 16) for v in re.findall(r"0x([0-9A-Fa-f]{2})", m.group(2))]
    assert len(got_data) == 2048, len(got_data)

    img = gen_boot_cat.draw_cat()
    indexed = gen_boot_cat.to_indices(img)
    want_data = []
    for i in range(0, len(indexed), 2):
        want_data.append((indexed[i] << 4) | (indexed[i + 1] if i + 1 < len(indexed) else 0))
    assert got_data == want_data, "boot cat header does not match the generator"

    # The shape is the original Nyx; only the palette changed. It must be a
    # white cat with red eyes, not the old dark typing cat.
    red = sum(1 for v in indexed if v in (10, 11))
    fur = sum(1 for v in indexed if v in (2, 3, 4, 5, 6, 7, 12))
    assert red > 20, red
    assert fur > 100, fur
    assert gen_boot_cat.PALETTE[3][0] > 200, "fur is not white"
    assert gen_boot_cat.PALETTE[10][0] > 200 and gen_boot_cat.PALETTE[10][1] < 100, "eyes are not red"

    ui = read("src/core/deepkit_ui.cpp")
    for const in ("CAT_Y = 54", "CAPTION_Y = 96", "FOOT_Y = 120", "BOOT_SHIFT = 46"):
        assert const in ui, const
    for needle in ("drawBootCat", "drawBrandCaption", "DK_BOOT_CAT", '"DeepKit"', '"S3"'):
        assert needle in ui, needle
    for old in ("pawDown", "termTick", "deepkit_cat_sprite", "TERM_COLS", "LAP_X"):
        assert old not in ui, old

    preview = read("tools/deepkit_preview.py")
    for pattern in (
        r"^CAT_Y = 54$",
        r"^CAPTION_Y = 96$",
        r"^FOOT_Y = 120$",
        r"^BOOT_SHIFT = 46$",
        r"^BOOT_CAT_Y = 50 \+ BOOT_SHIFT$",
    ):
        assert re.search(pattern, preview, re.M), pattern
    assert "def boot_cat():" in preview
    assert "DK_BOOT_CAT[" in preview

    assert not os.path.exists(os.path.join(ROOT, "src/core/deepkit_cat_sprite.h"))
    print("ok: %d icons, 16-byte rows, 64x64 recolored Nyx (%d red, %d fur), layout constants match, typing sprite gone"
          % (len(gen_icons.ICONS), red, fur))


if __name__ == "__main__":
    main()
