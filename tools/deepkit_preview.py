#!/usr/bin/env python3
"""Render DeepKit UI previews on a host machine.

The menus mirror the labels and layout of the C++ menu code and the Nyx scene
is drawn with the same primitives and palette as src/core/deepkit_ui.cpp, so
the pictures track what the firmware paints. This is a host-side render; the
firmware itself is built for the ESP32-S3 with PlatformIO.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 240, 135
SS = 4
BG = (8, 2, 18)
PRI = (184, 0, 255)
SEC = (255, 255, 255)
DIM = (60, 9, 108)
WHITE = (255, 255, 255)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def font(size, bold=False):
    """Scaled font with a fallback chain, so the tool runs on bare hosts."""
    px = max(6, int(size * SS))
    for path in ((FONT_B, FONT, "DejaVuSans-Bold.ttf") if bold else (FONT, FONT_B, "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(path, px)
        except OSError:
            continue
    try:
        return ImageFont.load_default(px)
    except TypeError:
        return ImageFont.load_default()


def caption_font(px=11):
    for path in (FONT, FONT_B, "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(path, px)
        except OSError:
            continue
    try:
        return ImageFont.load_default(px)
    except TypeError:
        return ImageFont.load_default()


def new_screen():
    img = Image.new("RGB", (W * SS, H * SS), BG)
    return img, ImageDraw.Draw(img)


def finish(img, name, outdir):
    img = img.resize((W, H), Image.LANCZOS)
    path = os.path.join(outdir, name + ".png")
    img.save(path)
    return img


def text(d, xy, s, color, size=9, bold=False, anchor=None):
    d.text((xy[0] * SS, xy[1] * SS), s, font=font(size, bold), fill=color, anchor=anchor)


def text_center(d, y, s, color, size=9, bold=False):
    d.text((W * SS / 2, y * SS), s, font=font(size, bold), fill=color, anchor="ma")


def glyph(d, x, y, label, color, bg):
    """Small 10x10 menu glyph, matching src/core/display.cpp drawMenuGlyph."""
    s = SS
    l = label.lower()
    w = max(1, s // 2)
    cx, cy = x + 5, y + 5

    def L(x0, y0, x1, y1):
        d.line([x0 * s, y0 * s, x1 * s, y1 * s], fill=color, width=w)

    def R(x0, y0, rw, rh, outline=True, fill=None):
        box = [x0 * s, y0 * s, (x0 + rw) * s, (y0 + rh) * s]
        d.rectangle(box, outline=color if outline else None, fill=fill, width=w)

    def E(ox, oy, r, outline=True, fill=None):
        box = [(cx + ox - r) * s, (cy + oy - r) * s, (cx + ox + r) * s, (cy + oy + r) * s]
        d.ellipse(box, outline=color if outline else None, fill=fill, width=w)

    if "rfid" in l:
        R(x + 1, y + 2, 8, 6)
        R(x + 3, y + 4, 3, 2)
        L(x + 2, y + 8, x + 2, y + 9)
        L(x + 8, y + 8, x + 8, y + 9)
    elif "wifi" in l or "web" in l or "network" in l:
        E(0, 1, 3)
        E(0, 1, 1)
        E(0, 1, 1, outline=False, fill=color)
    elif "bluetooth" in l or l == "ble" or "ble " in l:
        L(cx, y + 1, cx, y + 9)
        L(cx, y + 1, cx + 3, y + 4)
        L(cx + 3, y + 4, cx - 3, y + 7)
        L(cx, y + 9, cx + 3, y + 6)
        L(cx + 3, y + 6, cx - 3, y + 3)
    elif any(k in l for k in ("epson", "remote", "shutdown", "freeze", "mute", "hdmi", "usb", "video")) or l == "ir" or l.startswith("ir "):
        R(x + 2, y + 1, 6, 9)
        E(0, -2, 1, outline=False, fill=color)
        L(x + 8, y + 3, x + 9, y + 2)
        L(x + 8, y + 5, x + 9, y + 5)
        L(x + 8, y + 7, x + 9, y + 8)
    elif "file" in l or "littlefs" in l or "sd" in l:
        R(x + 1, y + 3, 8, 6)
        L(x + 1, y + 3, x + 4, y + 3)
        L(x + 4, y + 3, x + 5, y + 4)
        L(x + 5, y + 4, x + 9, y + 4)
    elif "script" in l or "js" in l:
        L(x + 3, y + 2, x + 1, y + 5)
        L(x + 1, y + 5, x + 3, y + 8)
        L(x + 7, y + 2, x + 9, y + 5)
        L(x + 9, y + 5, x + 7, y + 8)
        L(x + 5, y + 1, x + 5, y + 9)
    elif "clock" in l or "time" in l:
        E(0, 0, 4)
        L(cx, cy, cx, cy - 2)
        L(cx, cy, cx + 2, cy + 1)
    elif "sleep" in l or "idle" in l:
        E(1, 0, 4, outline=False, fill=color)
        E(3, -1, 4, outline=False, fill=bg)
    elif "power" in l:
        E(0, 0, 4)
        d.rectangle([(cx - 1) * s, y * s, (cx + 1) * s, (y + 4) * s], fill=bg)
        L(cx, y + 1, cx, y + 4)
    elif any(k in l for k in ("system", "config", "setting", "display", "bright", "cpu")):
        for dx, dy in ((0, -4), (3, -3), (4, 0), (3, 3), (0, 4), (-3, 3), (-4, 0), (-3, -3)):
            L(cx + dx * 2 // 3, cy + dy * 2 // 3, cx + dx, cy + dy)
        E(0, 0, 3)
        E(0, 0, 1, outline=False, fill=color)
    elif "about" in l or "info" in l:
        E(0, 0, 4)
        L(cx, cy - 1, cx, cy + 3)
        d.rectangle([(cx - 1) * s, (cy - 3) * s, (cx + 1) * s, (cy - 2) * s], fill=color)
    elif "back" in l or "exit" in l:
        L(x + 1, cy, x + 9, cy)
        L(x + 1, cy, x + 4, cy - 3)
        L(x + 1, cy, x + 4, cy + 3)
    elif "ethernet" in l:
        R(x + 2, y + 2, 6, 6)
        L(x + 3, y + 8, x + 3, y + 9)
        L(x + 5, y + 8, x + 5, y + 9)
        L(x + 7, y + 8, x + 7, y + 9)
    elif "rf" in l or "lora" in l or "nrf" in l or "gps" in l:
        L(cx, y + 2, cx, y + 9)
        L(cx, y + 2, cx - 3, y + 5)
        L(cx, y + 2, cx + 3, y + 5)
        E(0, 4, 1, outline=False, fill=color)
    elif "volume" in l or "sound" in l:
        R(x + 1, y + 3, 2, 4)
        d.polygon([(x + 3) * s, (y + 2) * s, (x + 3) * s, (y + 8) * s, (x + 7) * s, (y + 5) * s], fill=color)
        L(x + 8, y + 3, x + 8, y + 7)
    elif "up" in l:
        L(cx, y + 1, cx, y + 9)
        L(cx, y + 1, cx - 3, y + 4)
        L(cx, y + 1, cx + 3, y + 4)
    elif "down" in l:
        L(cx, y + 1, cx, y + 9)
        L(cx, y + 9, cx - 3, y + 6)
        L(cx, y + 9, cx + 3, y + 6)
    elif "left" in l:
        L(x + 1, cy, x + 9, cy)
        L(x + 1, cy, x + 4, cy - 3)
        L(x + 1, cy, x + 4, cy + 3)
    elif "right" in l:
        L(x + 1, cy, x + 9, cy)
        L(x + 9, cy, x + 6, cy - 3)
        L(x + 9, cy, x + 6, cy + 3)
    elif "enter" in l or "ok" in l:
        L(x + 1, y + 5, x + 4, y + 8)
        L(x + 4, y + 8, x + 9, y + 2)
    elif "menu" in l:
        L(x + 1, y + 3, x + 9, y + 3)
        L(x + 1, y + 5, x + 9, y + 5)
        L(x + 1, y + 7, x + 9, y + 7)
    else:
        E(0, 1, 2, outline=False, fill=color)
        E(-3, -2, 1, outline=False, fill=color)
        E(0, -3, 1, outline=False, fill=color)
        E(3, -2, 1, outline=False, fill=color)


def status_bar(d, title):
    d.rectangle([0, 0, W * SS, 11 * SS], fill=BG)
    text(d, (4, 1), title, SEC, 8, True)
    bx, by = W - 26, 3
    d.rectangle([bx * SS, by * SS, (bx + 16) * SS, (by + 5) * SS], outline=SEC, width=SS)
    d.rectangle([(bx + 17) * SS, (by + 1) * SS, (bx + 19) * SS, (by + 4) * SS], fill=SEC)
    d.rectangle([(bx + 1) * SS, (by + 1) * SS, (bx + 12) * SS, (by + 4) * SS], fill=SEC)


def draw_icon(d, name, cx, cy, r, color):
    """Simple vector icons in the spirit of the firmware's drawIcon()."""
    s = SS
    if name == "wifi":
        for rad in (r * 0.55, r * 0.95, r * 1.35):
            d.arc([cx * s - rad * s, (cy + r * 0.5) * s - rad * s,
                   cx * s + rad * s, (cy + r * 0.5) * s + rad * s],
                  225, 315, fill=color, width=max(1, int(1.6 * s)))
        d.ellipse([cx * s - 1.6 * s, (cy + r * 0.5) * s - 1.6 * s,
                   cx * s + 1.6 * s, (cy + r * 0.5) * s + 1.6 * s], fill=color)
    elif name == "bt":
        w = max(1, int(1.4 * s))
        d.line([cx * s, (cy - r) * s, cx * s, (cy + r) * s], fill=color, width=w)
        d.line([(cx) * s, (cy - r) * s, (cx + r * 0.65) * s, (cy - r * 0.4) * s], fill=color, width=w)
        d.line([(cx + r * 0.65) * s, (cy - r * 0.4) * s, (cx - r * 0.55) * s, (cy + r * 0.4) * s], fill=color, width=w)
        d.line([(cx - r * 0.55) * s, (cy + r * 0.4) * s, (cx + r * 0.65) * s, (cy + r) * s], fill=color, width=w)
    elif name == "rf":
        d.line([(cx) * s, (cy + r) * s, cx * s, (cy - r * 0.2) * s], fill=color, width=max(1, int(1.5 * s)))
        for rad in (r * 0.5, r * 0.85, r * 1.2):
            d.arc([cx * s - rad * s, (cy - r * 0.2) * s - rad * s,
                   cx * s + rad * s, (cy - r * 0.2) * s + rad * s],
                  200, 340, fill=color, width=max(1, int(1.3 * s)))
    elif name == "nrf":
        d.rectangle([(cx - r * 0.7) * s, (cy - r * 0.45) * s,
                     (cx + r * 0.7) * s, (cy + r * 0.45) * s], outline=color, width=max(1, int(1.3 * s)))
        for i in range(4):
            x = (cx - r * 0.45 + i * r * 0.3) * s
            d.line([(x, (cy - r * 0.8) * s), (x, (cy - r * 0.45) * s)], fill=color, width=max(1, s))
            d.line([(x, (cy + r * 0.45) * s), (x, (cy + r * 0.8) * s)], fill=color, width=max(1, s))
    elif name == "ir":
        d.ellipse([(cx - r * 0.55) * s, (cy - r * 0.35) * s,
                   (cx + r * 0.25) * s, (cy + r * 0.35) * s], fill=color)
        for i in range(3):
            x = cx + r * (0.45 + i * 0.3)
            d.line([(x * s, (cy - r * 0.5) * s), ((x + r * 0.22) * s, cy * s)], fill=color, width=max(1, s))
            d.line([((x + r * 0.22) * s, cy * s), (x * s, (cy + r * 0.5) * s)], fill=color, width=max(1, s))
    elif name == "rfid":
        d.rectangle([(cx - r * 0.9) * s, (cy - r * 0.55) * s,
                     (cx + r * 0.9) * s, (cy + r * 0.55) * s], outline=color, width=max(1, int(1.3 * s)))
        d.rectangle([(cx - r * 0.55) * s, (cy - r * 0.2) * s,
                     (cx - r * 0.15) * s, (cy + r * 0.2) * s], fill=color)
    elif name == "files":
        d.polygon([((cx - r) * s, (cy - r * 0.5) * s), ((cx - r * 0.2) * s, (cy - r * 0.5) * s),
                   ((cx) * s, (cy - r * 0.2) * s), ((cx + r) * s, (cy - r * 0.2) * s),
                   ((cx + r) * s, (cy + r * 0.6) * s), ((cx - r) * s, (cy + r * 0.6) * s)],
                  outline=color, width=max(1, int(1.3 * s)))
    elif name == "nyx":
        d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], outline=color, width=max(1, int(1.3 * s)))
        d.polygon([((cx - r) * s, (cy - r * 0.4) * s), ((cx - r * 0.65) * s, (cy - r * 1.35) * s),
                   ((cx - r * 0.25) * s, (cy - r * 0.6) * s)], fill=color)
        d.polygon([((cx + r) * s, (cy - r * 0.4) * s), ((cx + r * 0.65) * s, (cy - r * 1.35) * s),
                   ((cx + r * 0.25) * s, (cy - r * 0.6) * s)], fill=color)
        d.ellipse([(cx - r * 0.45) * s, (cy - r * 0.25) * s, (cx - r * 0.15) * s, (cy + r * 0.05) * s], fill=color)
        d.ellipse([(cx + r * 0.15) * s, (cy - r * 0.25) * s, (cx + r * 0.45) * s, (cy + r * 0.05) * s], fill=color)
    elif name == "tool":
        d.line([(cx - r * 0.55) * s, (cy + r * 0.6) * s, (cx + r * 0.25) * s, (cy - r * 0.3) * s],
               fill=color, width=max(1, int(1.5 * s)))
        d.ellipse([(cx + r * 0.05) * s, (cy - r * 0.75) * s, (cx + r * 0.75) * s, (cy - r * 0.05) * s],
                  outline=color, width=max(1, int(1.5 * s)))
        d.rectangle([(cx + r * 0.3) * s, (cy - r * 0.45) * s, (cx + r * 0.6) * s, (cy - r * 0.3) * s], fill=BG)
    elif name == "system":
        d.ellipse([(cx - r * 0.55) * s, (cy - r * 0.55) * s, (cx + r * 0.55) * s, (cy + r * 0.55) * s],
                  outline=color, width=max(1, int(1.4 * s)))
        for i in range(8):
            a = math.radians(i * 45)
            x0, y0 = cx + math.cos(a) * r * 0.65, cy + math.sin(a) * r * 0.65
            x1, y1 = cx + math.cos(a) * r * 0.95, cy + math.sin(a) * r * 0.95
            d.line([(x0 * s, y0 * s), (x1 * s, y1 * s)], fill=color, width=max(1, int(1.4 * s)))
    elif name == "clock":
        d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], outline=color, width=max(1, int(1.3 * s)))
        d.line([(cx * s, cy * s), (cx * s, (cy - r * 0.6) * s)], fill=color, width=max(1, int(1.2 * s)))
        d.line([(cx * s, cy * s), ((cx + r * 0.5) * s, cy * s)], fill=color, width=max(1, int(1.2 * s)))
    elif name == "bright":
        d.ellipse([(cx - r * 0.45) * s, (cy - r * 0.45) * s, (cx + r * 0.45) * s, (cy + r * 0.45) * s], fill=color)
        for i in range(8):
            a = math.radians(i * 45)
            d.line([((cx + math.cos(a) * r * 0.65) * s, (cy + math.sin(a) * r * 0.65) * s),
                    ((cx + math.cos(a) * r) * s, (cy + math.sin(a) * r) * s)], fill=color, width=max(1, s))
    elif name == "sleep":
        d.arc([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], 40, 320,
              fill=color, width=max(1, int(2 * s)))
        text(d, (cx + r * 0.2, cy - r * 0.8), "z", color, 8)
    elif name == "flip":
        d.rectangle([(cx - r * 0.45) * s, (cy - r) * s, (cx + r * 0.45) * s, (cy + r) * s],
                    outline=color, width=max(1, int(1.3 * s)))
        d.line([(cx - r * 1.1) * s, cy * s, (cx - r * 0.7) * s, cy * s], fill=color, width=max(1, s))
        d.polygon([((cx - r * 1.1) * s, cy * s), ((cx - r * 0.85) * s, (cy - r * 0.25) * s),
                   ((cx - r * 0.85) * s, (cy + r * 0.25) * s)], fill=color)


# ---------------------------------------------------------------------------
# Nyx: the procedural cat, mirrored from src/core/deepkit_ui.cpp
# ---------------------------------------------------------------------------
def _rgb(c):
    return (
        ((c >> 11) & 0x1F) * 255 // 31,
        ((c >> 5) & 0x3F) * 255 // 63,
        (c & 0x1F) * 255 // 31,
    )


N_BG0 = _rgb(0x0823)
N_BG1 = _rgb(0x1087)
N_BG2 = _rgb(0x20CA)
N_FLOOR = _rgb(0x290C)
N_EDGE = _rgb(0x49D2)
N_FUR = _rgb(0xBD3A)
N_FUR_MID = _rgb(0x8BD5)
N_FUR_LIGHT = _rgb(0xDE7D)
N_CREAM = _rgb(0xFF9B)
N_PINK = _rgb(0xF4F6)
N_EYE = _rgb(0x57F5)
N_GOLD = _rgb(0xFE49)
N_SHADOW = _rgb(0x1886)
N_BUBBLE = _rgb(0xFFBC)
N_INK = _rgb(0x1085)
N_MOON = _rgb(0xFFF0)

STAGE_TOP, FLOOR_Y, BODY_Y, FOOT_Y = 20, 108, 94, 122


def E(d, cx, cy, rx, ry, color):
    d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=color)


def C(d, cx, cy, r, color):
    E(d, cx, cy, r, r, color)


def TRI(d, pts, color):
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=color)


def LN(d, x0, y0, x1, y1, color, w=1):
    d.line([(x0 * SS, y0 * SS), (x1 * SS, y1 * SS)], fill=color, width=max(1, int(w * SS)))


def nyx_head(d, hx, hy, eyes="open", mouth=False, tongue=False):
    TRI(d, [(hx - 11, hy - 5), (hx - 9, hy - 18), (hx - 2, hy - 8)], N_FUR)
    TRI(d, [(hx + 11, hy - 5), (hx + 9, hy - 18), (hx + 2, hy - 8)], N_FUR)
    TRI(d, [(hx - 9, hy - 7), (hx - 8, hy - 15), (hx - 4, hy - 8)], N_PINK)
    TRI(d, [(hx + 9, hy - 7), (hx + 8, hy - 15), (hx + 4, hy - 8)], N_PINK)
    C(d, hx, hy, 12, N_FUR)
    E(d, hx - 4, hy - 5, 6, 4, N_FUR_LIGHT)
    E(d, hx, hy + 8, 8, 3, N_FUR_MID)
    E(d, hx - 3, hy + 4, 5, 4, N_CREAM)
    E(d, hx + 5, hy + 4, 5, 4, N_CREAM)
    TRI(d, [(hx, hy + 2), (hx + 4, hy + 2), (hx + 2, hy + 4)], N_PINK)
    if eyes == "open":
        E(d, hx - 4, hy - 1, 2, 3, N_EYE)
        E(d, hx + 4, hy - 1, 2, 3, N_EYE)
        LN(d, hx - 4, hy - 3, hx - 4, hy + 1, N_INK)
        LN(d, hx + 4, hy - 3, hx + 4, hy + 1, N_INK)
    elif eyes == "closed":
        LN(d, hx - 7, hy - 1, hx - 2, hy - 1, N_INK)
        LN(d, hx + 2, hy - 1, hx + 7, hy - 1, N_INK)
    elif eyes == "happy":
        LN(d, hx - 7, hy, hx - 4, hy - 3, N_INK)
        LN(d, hx - 4, hy - 3, hx - 1, hy, N_INK)
        LN(d, hx + 1, hy, hx + 4, hy - 3, N_INK)
        LN(d, hx + 4, hy - 3, hx + 7, hy, N_INK)
    else:
        d.rectangle([(hx - 7) * SS, (hy - 1) * SS, (hx - 2) * SS, hy * SS], fill=N_EYE)
        d.rectangle([(hx + 2) * SS, (hy - 1) * SS, (hx + 7) * SS, hy * SS], fill=N_EYE)
    if mouth:
        E(d, hx + 2, hy + 7, 4, 3, (8, 6, 20))
        TRI(d, [(hx - 1, hy + 5), (hx + 1, hy + 5), (hx, hy + 8)], N_MOON)
        TRI(d, [(hx + 3, hy + 5), (hx + 5, hy + 5), (hx + 4, hy + 8)], (240, 240, 230))
    elif tongue:
        E(d, hx + 2, hy + 8, 3, 3, N_PINK)
    else:
        LN(d, hx + 2, hy + 5, hx + 2, hy + 6, N_INK)
        LN(d, hx + 2, hy + 6, hx - 1, hy + 7, N_INK)
        LN(d, hx + 2, hy + 6, hx + 5, hy + 7, N_INK)
    LN(d, hx - 4, hy + 4, hx - 15, hy + 2, N_FUR_LIGHT)
    LN(d, hx - 4, hy + 5, hx - 16, hy + 6, N_FUR_LIGHT)
    LN(d, hx + 8, hy + 4, hx + 19, hy + 2, N_FUR_LIGHT)
    LN(d, hx + 8, hy + 5, hx + 20, hy + 6, N_FUR_LIGHT)


def nyx_tail(d, x, y, direction, sway, col):
    for i in range(5):
        px = x + direction * i * 4
        py = y - (i * i) // 2 + (sway * i) // 4
        rad = 4 - i // 2
        E(d, px, py, rad + 1, rad, N_FUR_LIGHT if i >= 3 else col)


def nyx_cat(d, cx, state="idle", now=0):
    if state == "sleep":
        breath = math.sin(now * 0.0013) * 1.5
        E(d, cx + 2, FLOOR_Y + 1, 26, 3, N_SHADOW)
        E(d, cx + 5, FLOOR_Y - 10, 21, 11 + breath, N_FUR)
        E(d, cx + 2, FLOOR_Y - 15, 12, 5, N_FUR_LIGHT)
        E(d, cx + 6, FLOOR_Y - 3, 16, 4, N_FUR_MID)
        E(d, cx + 22, FLOOR_Y - 7, 6, 5, N_FUR_MID)
        E(d, cx + 12, FLOOR_Y - 4, 6, 4, N_FUR)
        E(d, cx + 1, FLOOR_Y - 3, 5, 4, N_FUR_LIGHT)
        hx, hy = cx - 12, FLOOR_Y - 14
        TRI(d, [(hx - 9, hy - 4), (hx - 8, hy - 15), (hx - 1, hy - 7)], N_FUR)
        TRI(d, [(hx + 8, hy - 4), (hx + 7, hy - 14), (hx + 1, hy - 7)], N_FUR)
        TRI(d, [(hx - 7, hy - 6), (hx - 7, hy - 12), (hx - 3, hy - 7)], N_PINK)
        C(d, hx, hy, 10, N_FUR)
        E(d, hx - 3, hy - 4, 5, 3, N_FUR_LIGHT)
        E(d, hx - 2, hy + 3, 4, 3, N_CREAM)
        E(d, hx + 4, hy + 3, 4, 3, N_CREAM)
        TRI(d, [(hx + 1, hy + 2), (hx + 4, hy + 2), (hx + 2, hy + 4)], N_PINK)
        LN(d, hx - 6, hy - 1, hx - 2, hy - 1, N_INK)
        LN(d, hx + 2, hy - 1, hx + 6, hy - 1, N_INK)
        LN(d, hx - 3, hy + 4, hx - 11, hy + 3, N_FUR_LIGHT)
        LN(d, hx + 6, hy + 4, hx + 14, hy + 3, N_FUR_LIGHT)
        text(d, (cx + 14, FLOOR_Y - 36), "z", N_GOLD, 7)
        text(d, (cx + 22, FLOOR_Y - 48), "Z", N_GOLD, 12, True)
        return

    if state == "hiss":
        by = BODY_Y - 2
        E(d, cx, FLOOR_Y + 1, 24, 3, N_SHADOW)
        for i in range(5):
            E(d, cx - 18 - i * 2, by - 2 - i * 7, 6 - i // 3, 5 - i // 3,
              N_FUR_LIGHT if i >= 3 else N_FUR)
        E(d, cx, by + 2, 22, 13, N_FUR)
        for i in range(5):
            bx = cx - 14 + i * 7
            spike = 4 + (i % 2) * 2
            TRI(d, [(bx - 3, by - 10), (bx + 3, by - 10), (bx, by - 10 - spike)], N_FUR_LIGHT)
        E(d, cx - 6, by - 1, 11, 5, N_FUR_LIGHT)
        E(d, cx + 2, by + 9, 15, 4, N_FUR_MID)
        E(d, cx - 13, FLOOR_Y - 5, 5, 6, N_FUR_MID)
        E(d, cx + 11, FLOOR_Y - 5, 5, 6, N_FUR_MID)
        hx, hy = cx + 18, by - 10
        nyx_head(d, hx, hy, "slit", mouth=True)
        dx = [8, 11, 10, 14, 13, 17, 12, 16, 20, 15, 19, 23, 22, 26]
        dy = [-2, -6, 2, -1, 5, -4, 8, 3, -7, 10, 6, -2, 4, -5]
        for i in range(14):
            col = N_MOON if i % 3 == 0 else (N_FUR_LIGHT if i % 2 == 0 else N_PINK)
            px, py = hx + 16 + dx[i], hy + dy[i]
            d.rectangle([px * SS, py * SS, (px + 2) * SS, (py + 2) * SS], fill=col)
        return

    if state == "groom":
        by = BODY_Y + 1
        sway = math.sin(now * 0.0025) * 4
        E(d, cx, FLOOR_Y + 1, 20, 3, N_SHADOW)
        nyx_tail(d, cx + 14, FLOOR_Y - 6, 1, sway, N_FUR_MID)
        E(d, cx, by + 2, 16, 15, N_FUR)
        E(d, cx - 4, by - 2, 8, 8, N_FUR_LIGHT)
        E(d, cx + 4, by + 9, 10, 4, N_FUR_MID)
        E(d, cx - 10, FLOOR_Y - 3, 6, 4, N_FUR_MID)
        E(d, cx + 10, FLOOR_Y - 3, 6, 4, N_FUR_MID)
        hx, hy = cx + 6, by - 15
        nyx_head(d, hx, hy, "happy", tongue=True)
        lick = math.sin(now * 0.011) * 2
        E(d, hx + 11, hy + 7 + lick, 5, 7, N_FUR)
        E(d, hx + 11, hy + 6 + lick, 3, 4, N_FUR_LIGHT)
        E(d, hx + 11, hy + 11 + lick, 2, 2, N_PINK)
        for i in range(3):
            sx = hx + 16 + i * 4
            sy = hy + 2 - i * 5
            d.rectangle([sx * SS, sy * SS, (sx + 1) * SS, (sy + 1) * SS], fill=N_GOLD)
        return

    if state == "play":
        hop = abs(math.sin(now * 0.012)) * 5
        by = BODY_Y - hop
        E(d, cx, FLOOR_Y + 1, 20, 3, N_SHADOW)
        nyx_tail(d, cx - 17, by, -1, math.sin(now * 0.02) * 4 - 4, N_FUR)
        tft_legs(d, cx, by)
        E(d, cx, by, 21, 11, N_FUR)
        E(d, cx - 5, by - 4, 10, 4, N_FUR_LIGHT)
        E(d, cx + 2, by + 7, 14, 4, N_FUR_MID)
        nyx_head(d, cx + 18, by - 10, "open")
        for i in range(3):
            yy = by - 6 + i * 6
            LN(d, cx - 30 - i * 3, yy, cx - 22 - i * 3, yy, N_FUR_MID)
        return

    # idle
    breath = math.sin(now * 0.0021) * 1.5
    sway = math.sin(now * 0.0014) * 5
    by = BODY_Y + breath / 2
    E(d, cx, FLOOR_Y + 1, 23, 3, N_SHADOW)
    nyx_tail(d, cx - 16, BODY_Y + 3, -1, sway, N_FUR)
    E(d, cx - 9, FLOOR_Y - 3, 7, 4, N_FUR_MID)
    E(d, cx + 9, FLOOR_Y - 3, 7, 4, N_FUR_MID)
    E(d, cx, by, 20, 12 + breath, N_FUR)
    E(d, cx - 6, by - 4, 10, 5, N_FUR_LIGHT)
    E(d, cx + 2, by + 7, 14, 4, N_FUR_MID)
    nyx_head(d, cx + 15, by - 13, "open")


def tft_legs(d, cx, by):
    phase = int(by) & 1
    front, back = cx + 12, cx - 12
    if phase:
        E(d, front, FLOOR_Y - 4, 5, 4, N_FUR_MID)
        E(d, front + 6, FLOOR_Y - 9, 4, 6, N_FUR)
        E(d, back, FLOOR_Y - 4, 5, 4, N_FUR_MID)
        E(d, back + 6, FLOOR_Y - 9, 4, 6, N_FUR)
    else:
        E(d, front + 5, FLOOR_Y - 9, 4, 6, N_FUR_MID)
        E(d, front - 3, FLOOR_Y - 4, 5, 4, N_FUR)
        E(d, back + 5, FLOOR_Y - 9, 4, 6, N_FUR_MID)
        E(d, back - 3, FLOOR_Y - 4, 5, 4, N_FUR)


def yarn_ball(d, x, y):
    E(d, x, y, 9, 9, (6, 26, 42))
    C(d, x, y, 6, N_FUR_MID)
    C(d, x, y, 5, N_GOLD)
    LN(d, x - 3, y - 2, x + 2, y + 3, (200, 170, 130))
    LN(d, x - 1, y - 4, x + 3, y + 1, (200, 170, 130))
    C(d, x - 2, y - 2, 1, N_MOON)


def nyx_backdrop(d, score=3):
    d.rectangle([0, 0, W * SS, H * SS], fill=N_BG0)
    for y in range(STAGE_TOP, FLOOR_Y):
        col = N_BG0 if y < 54 else (N_BG1 if y < 82 else N_BG2)
        d.rectangle([0, y * SS, W * SS, (y + 1) * SS - 1], fill=col)
    for i in range(34):
        x = (i * 71 + 13) % (W - 6) + 3
        y = STAGE_TOP + 3 + ((i * 37) % 55)
        col = N_MOON if i % 5 == 0 else (N_FUR_MID if i % 3 == 0 else (255, 255, 255))
        d.rectangle([x * SS, y * SS, (x + 1) * SS - 1, (y + 1) * SS - 1], fill=col)
    C(d, 214, 32, 9, N_MOON)
    C(d, 218, 30, 8, N_BG0)
    d.rectangle([0, FLOOR_Y * SS, W * SS, (FLOOR_Y + 1) * SS - 1], fill=N_EDGE)
    text(d, (8, 1), "NYX", N_FUR_LIGHT, 12, True)
    text(d, (48, 7), "the yarn cat", N_FUR_MID, 7)
    C(d, W - 52, 9, 5, N_GOLD)
    text(d, (W - 42, 1), str(score), N_GOLD, 12, True)
    text_center(d, FOOT_Y + 3, "M5 play   Side mood   hold: menu", N_FUR_MID, 7)


def nyx_bubble(d, cx, txt):
    w = len(txt) * 6 + 14
    x = max(5, min(cx + 15 - w // 2, W - 5 - w))
    y = 23
    d.rounded_rectangle([x * SS, y * SS, (x + w) * SS, (y + 18) * SS], radius=6 * SS,
                        fill=N_BUBBLE, outline=N_INK, width=max(1, SS // 2))
    d.polygon([((x + w // 2 - 4) * SS, (y + 17) * SS), ((x + w // 2 + 4) * SS, (y + 17) * SS),
               ((x + w // 2 - 1) * SS, (y + 24) * SS)], fill=N_BUBBLE)
    text(d, (x + w / 2, y + 6), txt, N_INK, 7, anchor="ma")


def screen_nyx(state="idle", bubble=None, score=3, ball=None):
    img = Image.new("RGB", (W * SS, H * SS), N_BG0)
    d = ImageDraw.Draw(img)
    nyx_backdrop(d, score)
    if ball:
        yarn_ball(d, ball[0], ball[1])
    nyx_cat(d, 80, state, 0)
    if bubble:
        nyx_bubble(d, 80, bubble)
    return img


def screen_home():
    return screen_nyx("idle", "Funny, right?", 3, (170, 99))


def screen_nyx_play():
    return screen_nyx("play", "Mine!", 4, (128, 92))


def screen_nyx_sleep():
    return screen_nyx("sleep", "zzz...", 4, None)


def screen_nyx_groom():
    return screen_nyx("groom", "Clean paw.", 4, None)


def screen_nyx_hiss():
    return screen_nyx("hiss", "HSSS!", 4, None)


def screen_home_grid():
    img, d = new_screen()
    status_bar(d, "DeepKit")
    items = [
        ("wifi", "Wireless"),
        ("ir", "IR Remote"),
        ("files", "Files"),
        ("tool", "Tools"),
        ("nyx", "Nyx"),
        ("system", "System"),
    ]
    cols, rows = 3, 2
    x0, y0 = 7, 28
    cw, ch = 68, 44
    sel = 0  # the firmware starts on Wireless
    for idx, (icon, label) in enumerate(items):
        c, r = idx % cols, idx // cols
        cell_x, cell_y = x0 + cw * c, y0 + ch * r
        if idx == sel:
            d.rounded_rectangle([(cell_x + 1) * SS, (cell_y + 1) * SS,
                                 (cell_x + cw - 1) * SS, (cell_y + ch - 1) * SS],
                                radius=3 * SS, fill=PRI)
        col = SEC if idx == sel else PRI
        draw_icon(d, icon, cell_x + cw / 2, cell_y + 19, 10, col)
        text(d, (cell_x + cw / 2, cell_y + ch - 12), label, SEC, 6.5, idx == sel, anchor="ma")
    text_center(d, H - 10, "M5 next   Side prev", PRI, 7)
    return img


def screen_boot_logo():
    path = os.path.join(ROOT, "screenshots", "deepkit_boot_logo.png")
    if os.path.exists(path):
        return Image.open(path).convert("RGB")
    img = Image.new("RGB", (W * SS, H * SS), (0, 0, 0))
    d = ImageDraw.Draw(img)
    nyx_cat(d, 100, "idle", 0)
    text_center(d, 8, "DeepKit", SEC, 14, True)
    return img


def screen_system():
    img, d = new_screen()
    status_bar(d, "System")
    rows = [("clock", "Clock"), ("bright", "Brightness"), ("wifi", "Web UI"),
            ("sleep", "Deep Sleep"), ("flip", "Flip Screen"), (None, "Display & UI"),
            (None, "System Config"), (None, "Power"), (None, "About"),
            (None, "Main Menu")]
    y = 17
    sel = 2
    for i, (icon, label) in enumerate(rows):
        if i == sel:
            d.rounded_rectangle([5 * SS, (y - 1) * SS, (W - 5) * SS, (y + 11) * SS], radius=3 * SS, fill=PRI)
        d.rounded_rectangle([5 * SS, (y - 1) * SS, (W - 5) * SS, (y + 11) * SS], radius=3 * SS,
                            outline=SEC if i == sel else DIM, width=max(1, SS // 2))
        glyph(d, 8, y + 1, label, SEC if i == sel else PRI, PRI if i == sel else BG)
        text(d, (22, y), label, SEC, 8, i == sel)
        y += 13
    return img


def screen_sleep_info():
    """Mirrors deepSleepInfo() in src/core/deepkit_ui.cpp."""
    img, d = new_screen()
    text_center(d, 18, "Deep Sleep", SEC, 13, True)
    text_center(d, 48, "30 s idle -> deep sleep", PRI, 8)
    text_center(d, 62, "CPU, WiFi and Bluetooth off", PRI, 8)
    text_center(d, 76, "Nyx keeps her yarn score", PRI, 8)
    text_center(d, 90, "wake: M5 or Side", PRI, 8)
    text_center(d, 110, "any key sleeps now", SEC, 8)
    return img


def screen_epson():
    img, d = new_screen()
    status_bar(d, "IR")
    text_center(d, 16, "Epson Projector", SEC, 7, True)
    rows = ["Shutdown (all codes)", "Power Off (83 55)", "Power toggle (83 55)",
            "Freeze (83 55)", "A/V Mute (83 55)", "Power Off (81 03)",
            "Full remote (83 55)", "Back"]
    y = 25
    for r in rows:
        selected = (r == "Power Off (83 55)")
        if selected:
            d.rounded_rectangle([5 * SS, (y - 2) * SS, (W - 5) * SS, (y + 9) * SS], radius=3 * SS, fill=PRI)
        d.rounded_rectangle([5 * SS, (y - 2) * SS, (W - 5) * SS, (y + 9) * SS], radius=3 * SS,
                            outline=SEC if selected else DIM, width=max(1, SS // 2))
        glyph(d, 7, y, r, SEC if selected else PRI, PRI if selected else BG)
        text(d, (20, y + 1), r[:31], SEC, 6, selected)
        y += 13
    return img


def screen_webui():
    img, d = new_screen()
    status_bar(d, "Web UI")
    text_center(d, 18, "DeepKit Web", SEC, 10, True)
    lines = [
        "AP: DeepKitNet / deepkitnet",
        "URL: http://172.0.0.1",
        "     http://deepkit.local",
        "User: admin   Pass: deepkit",
        "Screen mirror, files, terminal",
        "Press Esc to stop",
    ]
    y = 34
    for i, line in enumerate(lines):
        text_center(d, y, line, SEC if i < 4 else (200, 200, 200), 6.0, i == 0)
        y += 13
    return img


def main():
    outdir = os.path.join(ROOT, "screenshots")
    os.makedirs(outdir, exist_ok=True)
    screens = [
        ("deepkit_home", screen_home()),
        ("deepkit_nyx_play", screen_nyx_play()),
        ("deepkit_nyx_sleep", screen_nyx_sleep()),
        ("deepkit_nyx_groom", screen_nyx_groom()),
        ("deepkit_nyx_hiss", screen_nyx_hiss()),
        ("deepkit_home_grid", screen_home_grid()),
        ("deepkit_system", screen_system()),
        ("deepkit_deep_sleep", screen_sleep_info()),
        ("deepkit_epson", screen_epson()),
        ("deepkit_webui", screen_webui()),
    ]
    saved = []
    for name, img in screens:
        saved.append(finish(img, name, outdir))

    # Composite sheet with device-like bezels and captions.
    pad = 14
    cap = 16
    cols = 3
    rows = (len(screens) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (W + pad) + pad, rows * (H + pad + cap) + pad), (6, 9, 16))
    sd = ImageDraw.Draw(sheet)
    capfont = caption_font(11)
    for i, ((name, _), img) in enumerate(zip(screens, saved)):
        c = i % cols
        r = i // cols
        x = pad + c * (W + pad)
        y = pad + r * (H + pad + cap)
        sheet.paste(img, (x, y))
        sd.rectangle([x - 1, y - 1, x + W, y + H], outline=(45, 70, 100), width=1)
        sd.text((x, y + H + 3), name.replace("deepkit_", "").replace("_", " "),
                font=capfont, fill=(150, 190, 220))
    sheet.save(os.path.join(outdir, "deepkit_preview.png"))
    print("wrote", len(saved) + 1, "images to", outdir)


if __name__ == "__main__":
    main()
