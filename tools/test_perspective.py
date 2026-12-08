#!/usr/bin/env python3
"""Check the tilted laptop geometry against Nyx's paw.

The screen and keyboard are quads with a short far-left edge and a taller
near-right edge. This test keeps the geometry honest: the near paw must land
on the keyboard, and no part of the screen may reach into the sprite.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, "src", "core", "deepkit_ui.cpp")
PREVIEW = os.path.join(ROOT, "tools", "deepkit_preview.py")

PAW_TOP = 98
PAW_BOTTOM = 105


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def constants(text):
    names = (
        "SCR_LX", "SCR_RX", "SCR_LTY", "SCR_RTY", "SCR_LBY", "SCR_RBY",
        "TERM_X", "TERM_Y", "TERM_COLS", "TERM_ROWS", "TERM_LH",
        "BASE_LX", "BASE_RX", "BASE_LTY", "BASE_RTY", "BASE_LBY", "BASE_RBY",
        "LAP_LX", "LAP_RX", "LAP_LTY", "LAP_RTY", "LAP_LBY", "LAP_RBY",
        "CAT_X",
    )
    out = {}
    for name in names:
        m = re.search(r"\b%s\s*=\s*(-?\d+)" % name, text)
        if not m:
            raise SystemExit("missing constant %s" % name)
        out[name] = int(m.group(1))
    return out


def lerp(a, b, x, x0, x1):
    # Match C++ integer division (truncation toward zero).
    return a + int((x - x0) * (b - a) / (x1 - x0))


def main():
    ui = read(UI)
    pv = read(PREVIEW)
    c = constants(ui)

    preview_tuples = (
        (r"^SCR_LX, SCR_RX = (\d+), (\d+)$", ("SCR_LX", "SCR_RX")),
        (r"^SCR_LTY, SCR_RTY = (\d+), (\d+)$", ("SCR_LTY", "SCR_RTY")),
        (r"^SCR_LBY, SCR_RBY = (\d+), (\d+)$", ("SCR_LBY", "SCR_RBY")),
        (r"^BASE_LX, BASE_RX = (\d+), (\d+)$", ("BASE_LX", "BASE_RX")),
        (r"^BASE_LTY, BASE_RTY = (\d+), (\d+)$", ("BASE_LTY", "BASE_RTY")),
        (r"^BASE_LBY, BASE_RBY = (\d+), (\d+)$", ("BASE_LBY", "BASE_RBY")),
        (r"^LAP_LX, LAP_RX = (\d+), (\d+)$", ("LAP_LX", "LAP_RX")),
        (r"^LAP_LTY, LAP_RTY = (\d+), (\d+)$", ("LAP_LTY", "LAP_RTY")),
        (r"^LAP_LBY, LAP_RBY = (\d+), (\d+)$", ("LAP_LBY", "LAP_RBY")),
        (r"^CAT_X, CAT_Y = (\d+), (\d+)$", ("CAT_X",)),
    )
    for pattern, names in preview_tuples:
        m = re.search(pattern, pv, re.M)
        assert m, "preview tuple %s" % (names,)
        for name, value in zip(names, m.groups()):
            assert c[name] == int(value), "preview %s" % name
    term = re.search(
        r"^TERM_X, TERM_Y, TERM_COLS, TERM_ROWS, TERM_LH = (\d+), (\d+), (\d+), (\d+), (\d+)$",
        pv,
        re.M,
    )
    assert term, "preview terminal tuple"
    assert tuple(int(v) for v in term.groups()) == (
        c["TERM_X"], c["TERM_Y"], c["TERM_COLS"], c["TERM_ROWS"], c["TERM_LH"]
    )

    assert c["SCR_RX"] > c["SCR_LX"] and c["BASE_RX"] > c["BASE_LX"]
    assert c["SCR_RTY"] > c["SCR_LTY"], "near screen top must drop toward the cat"
    assert c["SCR_RBY"] > c["SCR_LBY"], "near screen bottom must be lower"
    assert (c["SCR_RBY"] - c["SCR_RTY"]) > (c["SCR_LBY"] - c["SCR_LTY"])
    assert c["BASE_RTY"] > c["BASE_LTY"], "near keyboard top must be lower"
    assert c["BASE_RBY"] > c["BASE_LBY"], "near keyboard bottom must be lower"
    assert (c["BASE_RBY"] - c["BASE_RTY"]) > (c["BASE_LBY"] - c["BASE_LTY"])
    assert c["LAP_RTY"] > c["LAP_LTY"], "laptop top must drop toward the cat"
    assert c["LAP_RBY"] > c["LAP_LBY"], "laptop bottom must drop toward the cat"
    assert (c["LAP_RBY"] - c["LAP_RTY"]) > (c["LAP_LBY"] - c["LAP_LTY"])

    def screen_bottom(x):
        return lerp(c["SCR_LBY"], c["SCR_RBY"], x, c["SCR_LX"], c["SCR_RX"])

    def screen_top(x):
        return lerp(c["SCR_LTY"], c["SCR_RTY"], x, c["SCR_LX"], c["SCR_RX"])

    def base_top(x):
        return lerp(c["BASE_LTY"], c["BASE_RTY"], x, c["BASE_LX"], c["BASE_RX"])

    def base_bottom(x):
        return lerp(c["BASE_LBY"], c["BASE_RBY"], x, c["BASE_LX"], c["BASE_RX"])

    assert screen_bottom(c["SCR_RX"]) < PAW_TOP, "screen reaches the paw"
    assert c["TERM_X"] + (c["TERM_ROWS"] - 1) // 2 + c["TERM_COLS"] * 6 <= c["SCR_RX"]
    assert screen_top(c["TERM_X"]) + 8 <= c["TERM_Y"], "terminal starts under the header"
    assert c["TERM_Y"] + c["TERM_ROWS"] * c["TERM_LH"] <= screen_bottom(
        c["TERM_X"] + c["TERM_COLS"] * 6
    ), "terminal falls off the screen"

    near_x = c["CAT_X"] + 1
    far_x = c["CAT_X"] + 20
    assert base_top(near_x) <= PAW_TOP, "near paw starts above the keyboard"
    assert base_bottom(near_x) >= PAW_BOTTOM, "near paw falls past the keyboard"
    assert base_top(far_x) <= PAW_TOP, "far paw starts above the keyboard"
    assert base_bottom(far_x) >= PAW_BOTTOM, "far paw falls past the keyboard"
    assert c["SCR_RX"] < c["CAT_X"] + 10, "cat is too far right"

    print(
        "ok: perspective screen %d..%d (far %d high, near %d high), "
        "keyboard far/near %d/%d, paw on keys at x=%d,%d"
        % (
            c["SCR_LX"], c["SCR_RX"],
            c["SCR_LBY"] - c["SCR_LTY"],
            c["SCR_RBY"] - c["SCR_RTY"],
            c["BASE_LBY"] - c["BASE_LTY"],
            c["BASE_RBY"] - c["BASE_RTY"],
            near_x, far_x,
        )
    )


if __name__ == "__main__":
    main()
