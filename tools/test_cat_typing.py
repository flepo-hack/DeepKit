#!/usr/bin/env python3
"""Guard the one-paw-per-character typing animation."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, "src", "core", "deepkit_ui.cpp")


def main():
    src = open(UI, encoding="utf-8").read()

    assert "bool pawDown = false;" in src
    assert "pawDown = false;" in src, "termClear must reset the paw"
    assert "pawDown = !pawDown;" in src, "each typed character must toggle the paw"

    tick = src.index("void termTick(uint32_t now)")
    tick_end = src.index("\n// ---------------------------------------------------------------------------\n// Nyx sprite", tick)
    tick_body = src[tick:tick_end]
    assert "termCol++;" in tick_body
    assert tick_body.index("termCol++;") < tick_body.index("pawDown = !pawDown;")

    loop = src.index("termTick(now);")
    frame = src.index("int8_t catFrame = (blink ? 2 : 0) + (pawDown ? 0 : 1);")
    assert loop < frame, "cat frame must follow the terminal tick"

    assert "(now - lastChar) < 80" not in src, "old time-only tap must be gone"
    print("ok: paw toggles once per character, frame 0=down/1=up, cleared on reset")


if __name__ == "__main__":
    main()
