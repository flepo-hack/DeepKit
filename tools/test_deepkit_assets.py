#!/usr/bin/env python3
"""Check the generated DeepKit assets against the firmware sources.

This test uses only the Python standard library: gen_icons and gen_nyx keep
the icon and Nyx pixel data independent of Pillow, so it runs in CI without
extra packages.

Run: python3 tools/test_deepkit_assets.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_icons
import gen_nyx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The menu icon "cat" (DK_ICON_CAT) used by the category rail and grid.
CAT_ICON = [
    0x0000, 0x0808, 0x0C18, 0x1E3C, 0x1FFC, 0x3F7E, 0x280A, 0x180C,
    0x7227, 0x180C, 0x788F, 0x19CC, 0x0808, 0x0630, 0x03E0, 0x0000,
]


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def parse_head_cpp(text):
    m = re.search(r"DK_NYX_HEAD\[DK_NYX_H \* DK_NYX_W\] = \{(.*?)\};", text, re.S)
    assert m, "DK_NYX_HEAD table not found"
    rows = []
    for line in m.group(1).strip().splitlines():
        line = line.strip().rstrip(",")
        if line:
            rows.append([int(v) for v in line.split(",")])
    return rows


def main():
    # --- Icon set ------------------------------------------------------------
    data_cpp = read("src/core/deepkit_icons_data.cpp")
    entries = data_cpp.count("{ //")
    assert entries == len(gen_icons.ICONS), (entries, len(gen_icons.ICONS))
    for name in gen_icons.ICONS:
        rows = gen_icons.make(name)
        assert len(rows) == 16, name
        assert all(0 <= r <= 0xFFFF for r in rows), name
    assert gen_icons.make("cat") == CAT_ICON, "menu cat icon changed"
    parsed_icons = {}
    for m in re.finditer(r"\{ // (\w+)\n\s+([0-9A-Fx, ]+)\n    \},", data_cpp):
        parsed_icons[m.group(1)] = [int(v, 16) for v in m.group(2).split(",")]
    assert list(parsed_icons) == gen_icons.ICONS, "icon list out of sync"
    for name in gen_icons.ICONS:
        assert parsed_icons[name] == gen_icons.make(name), "stale icon data: " + name

    icons_h = read("src/core/deepkit_icons_data.h")
    m = re.search(r"DK_ICON_COUNT\s*=\s*(\d+)", icons_h)
    assert m and int(m.group(1)) == len(gen_icons.ICONS)

    # --- Nyx: one static line-art cat head (35x30) ---------------------------
    rows = gen_nyx.make()
    assert (gen_nyx.W, gen_nyx.H) == (35, 30)
    assert len(rows) == 30
    for y, row in enumerate(rows):
        assert len(row) == 35, y
        assert all(0 <= v <= 2 for v in row), y
        assert row == row[::-1], "Nyx glyph is not symmetric on row %d" % y

    def count(color):
        return sum(1 for row in rows for v in row if v == color)

    assert count(gen_nyx.BLACK) > 550, "Nyx black fill missing"
    assert count(gen_nyx.WHITE) > 140, "Nyx white outline missing"
    # White outline pixels touch the canvas border on the ear tips/whiskers and
    # the black fill is surrounded by white, so both colours must be present.
    assert any(rows[0][x] == gen_nyx.WHITE for x in range(35)), "ear tips missing"
    assert rows[14][17] == gen_nyx.BLACK, "head fill missing"
    # No animation frames in the generator.
    for old in ("FRAMES", "build_frames", "TAIL", "BLINK", "HAPPY", "SLEEP"):
        assert not hasattr(gen_nyx, old), old

    nyx_h = read("src/core/deepkit_nyx_data.h")
    assert "#define DK_NYX_W 35" in nyx_h and "#define DK_NYX_H 30" in nyx_h
    assert "DK_NYX_HEAD[DK_NYX_H * DK_NYX_W]" in nyx_h
    for name in ("NONE", "BLACK", "WHITE"):
        assert "DK_NYX_%s" % name in nyx_h, name
    for old in ("FRAME_COUNT", "DK_NYX_RED", "DK_NYX_ROSE", "DK_NYX_GREY", "DK_NYX_CYAN",
                "TAIL_A", "TAIL_B", "BLINK", "HAPPY", "SLEEP"):
        assert old not in nyx_h, old
    for color in (gen_nyx.BLACK, gen_nyx.WHITE):
        assert "0x%04X" % gen_nyx.COLORS[color] in nyx_h, hex(gen_nyx.COLORS[color])

    nyx_cpp = read("src/core/deepkit_nyx_data.cpp")
    assert parse_head_cpp(nyx_cpp) == rows, "stale Nyx glyph (run tools/gen_nyx.py)"

    nyx_hdr = read("src/core/deepkit_nyx.h")
    assert "void dkNyxDraw(int cx, int cy, int scale);" in nyx_hdr
    nyx_impl = read("src/core/deepkit_nyx.cpp")
    assert "DK_NYX_HEAD" in nyx_impl and "dkNyxDraw(int cx, int cy, int scale)" in nyx_impl
    for old in ("DKNyxFrameId", "DK_NYX_FRAMES", "DK_NYX_RED", "DK_NYX_CYAN"):
        assert old not in nyx_impl and old not in nyx_hdr, old

    # --- Firmware UI wiring --------------------------------------------------
    ui = read("src/core/deepkit_ui.cpp")
    for const in ("NYX_SCALE = 3", "CAT_Y = 50", "CAPTION_Y = 101", "FOOT_Y = 120",
                  "BOOT_CAT_Y = 58", "HUD_REFRESH_MS = 500"):
        assert const in ui, const
    for needle in (
        '#include "deepkit_nyx.h"', "dkNyxDraw", "drawNyx", "drawHud",
        '"DeepKit"', '"S3"', "C_ACCENT = 0xE4BF", "C_ACCENT_DIM = 0x9B79",
        "C_PINK = 0xFCFC", "C_ALERT = 0xF800",
    ):
        assert needle in ui, needle
    for old in ("WiFi + Bluetooth off", "preparing sleep", "sleeping in",
                "M5 or Side = sleep now"):
        assert old not in ui, old
    m = re.search(r"void deepSleepInfo\(\) \{(.*?)\n\}", ui, re.S)
    assert m, "deepSleepInfo missing"
    body = m.group(1)
    assert "drawNyx(tftWidth / 2, tftHeight / 2, 2)" in body
    assert "goToDeepSleep();" in body
    for bad in ("drawString", "drawCentreString", "drawRightString", "setTextColor", '"'):
        assert bad not in body, "deep-sleep screen still draws text: " + bad
    for old in ("drawBootCat", "pawDown", "termTick", "deepkit_cat_sprite", "TERM_COLS", "LAP_X",
                "DK_BOOT_CAT", "deepkit_boot_cat", "BOOT_SHIFT", "C_MAGENTA",
                "DK_NYX_IDLE", "DK_NYX_HAPPY", "DK_NYX_SLEEP", "DK_NYX_BLINK",
                "DK_NYX_TAIL_A", "DK_NYX_TAIL_B", "PURR_MS", "NAP_AFTER_MS", "BLINK_MS",
                "redrawNyx"):
        assert old not in ui, old
    for old in ("C_RED", "C_GREEN", "C_GREEN_DIM", "C_CYAN"):
        assert old not in ui, "old red/mint palette name still in deepkit_ui.cpp: " + old

    theme = read("src/core/theme.h")
    assert "DEFAULT_PRICOLOR 0xE4BF" in theme, "theme primary is not DeepKit lilac"
    assert "DEFAULT_SECCOLOR 0xFF3F" in theme, "theme secondary is not pale lilac"
    assert "DEFAULT_BGCOLOR 0x1063" in theme, "theme background is not dark plum"
    config = read("src/core/config.cpp")
    assert "priColor == 0xE1C6" in config, "old red theme is not migrated"
    assert "priColor == 0xB81F" in config, "old purple theme is not migrated"
    assert "priColor == 0xE4BF" not in config, "lilac theme is being migrated away"

    # --- Host preview mirrors the firmware -----------------------------------
    preview = read("tools/deepkit_preview.py")
    for pattern in (
        r"^NYX_SCALE = 3$",
        r"^CAT_Y = 50$",
        r"^CAPTION_Y = 101$",
        r"^FOOT_Y = 120$",
        r"^BOOT_CAT_Y = 58$",
    ):
        assert re.search(pattern, preview, re.M), pattern
    assert "import gen_nyx" in preview
    assert "def draw_nyx" in preview
    assert "def nyx_rows" in preview
    assert "DK_BOOT_CAT" not in preview and "(189, 0, 255)" not in preview
    for needle in (
        "PRI = (230, 149, 255)", "C_ACCENT = rgb565(0xE4BF)", "C_ACCENT_DIM = rgb565(0x9B79)",
        "C_PINK = rgb565(0xFCFC)", "C_ALERT = rgb565(0xF800)",
    ):
        assert needle in preview, needle
    for old in ("(230, 57, 49)", "GREEN = (90, 255, 150)", "CYAN = (80, 230, 255)", "C_GREEN", "C_CYAN", "C_RED"):
        assert old not in preview, "old red/mint palette still in preview: " + old
    for old in ("build_frames", "NYX_ROSE", "NYX_GREY", "NYX_FRAMES", "frame=",
                "dp_finish_img", "Nyx purr", "Nyx nap", "WiFi + Bluetooth off",
                "preparing sleep", "sleeping in", "sleep now"):
        assert old not in preview, old
    dm = re.search(r"def deep_sleep\(\):(.*?)\n\n\n", preview, re.S)
    assert dm and "draw_nyx(d, W // 2, H // 2, 2)" in dm.group(1)
    for bad in ("text", "Deep Sleep"):
        assert bad not in dm.group(1), "deep-sleep preview still draws text"

    for path in (
        "src/core/deepkit_cat_sprite.h",
        "src/core/deepkit_boot_cat.h",
        "tools/gen_cat_sprite.py",
        "tools/gen_boot_cat.py",
        "screenshots/deepkit_boot_cat.png",
        "screenshots/deepkit_nyx_frames.png",
        "screenshots/deepkit_home_purr.png",
        "screenshots/deepkit_home_nap.png",
    ):
        assert not os.path.exists(os.path.join(ROOT, path)), path

    print(
        "ok: %d icons, static Nyx cat head (35x30) in sync, layout constants match, lilac palette, old sprites gone"
        % len(gen_icons.ICONS)
    )


if __name__ == "__main__":
    main()
