#!/usr/bin/env python3
"""Render DeepKit UI previews from the real firmware ASCII assets.

The boot/cat frames are parsed straight out of src/core/deepkit_art.h so the
pictures always match what the firmware prints.  The menu screens mirror the
labels and layout used by the C++ menu code.  This is a host-side render; the
firmware itself is built for the ESP32-S3 with PlatformIO.
"""
import math
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 240, 135
SS = 4
BG = (8, 2, 18)
PRI = (184, 0, 255)
SEC = (255, 255, 255)
DIM = (60, 9, 108)
WHITE = (255, 255, 255)
CAT_BG = (8, 2, 18)
CAT_PRI = (188, 70, 240)
CAT_SEC = (255, 209, 232)
CAT_DIM = (60, 9, 108)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def parse_art(path):
    txt = open(path, encoding="utf-8").read()
    frames = {}
    for m in re.finditer(r"static const char \*const (\w+)\[\] = \{(.*?)\};", txt, re.S):
        name = m.group(1)
        lines = re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(2))
        lines = [l.encode("utf-8").decode("unicode_escape") for l in lines]
        frames[name] = lines
    return frames


sys.path.insert(0, os.path.join(ROOT, "tools"))
import gen_deepkit_cat as catgen


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size * SS)


def new_screen():
    img = Image.new("RGB", (W * SS, H * SS), BG)
    return img, ImageDraw.Draw(img)


def cat_screen():
    img = Image.new("RGB", (W * SS, H * SS), CAT_BG)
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


def paste_cat(img, frame, x, y, color=None):
    w, h = catgen.OUT_W, catgen.OUT_H
    src = catgen.FRAMES[frame].resize((w, h), Image.NEAREST)
    rgb = src.convert("RGB").resize((w * SS, h * SS), Image.NEAREST)
    px = src.load()
    mask = Image.new("1", (w, h), 0)
    mp = mask.load()
    for yy in range(h):
        for xx in range(w):
            if px[xx, yy] != 0:
                mp[xx, yy] = 1
    mask = mask.resize((w * SS, h * SS), Image.NEAREST)
    img.paste(rgb, (x * SS, y * SS), mask)


def stars(d):
    for i in range(48):
        x = (i * 53 + 17) % W
        y = (i * 31 + 9) % 112
        c = CAT_SEC if i % 7 == 0 else (CAT_PRI if i % 3 == 0 else CAT_DIM)
        d.rectangle([x * SS, y * SS, (x + 1) * SS - 1, (y + 1) * SS - 1], fill=c)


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


def circle(d, x, y, r, color):
    d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=color)


def ball(d, x, y, r, sec=None, dim=None, white=None, glow=None):
    sec = SEC if sec is None else sec
    dim = DIM if dim is None else dim
    white = WHITE if white is None else white
    glow = (4, 26, 42) if glow is None else glow
    circle(d, x, y, r + 4, glow)
    circle(d, x, y, r + 2, dim)
    circle(d, x, y, r, sec)
    circle(d, x, y, r - 2, white)


def glyphs(d, color=None, bg=None):
    color = SEC if color is None else color
    bg = BG if bg is None else bg
    d.polygon([(18 * SS, 121 * SS), (18 * SS, 131 * SS), (28 * SS, 126 * SS)], fill=color)
    circle(d, 120, 126, 6, color)
    circle(d, 123, 124, 6, bg)
    d.polygon([(218 * SS, 126 * SS), (226 * SS, 121 * SS), (226 * SS, 131 * SS)], fill=color)
    d.line([(226 * SS, 126 * SS), (234 * SS, 126 * SS)], fill=color, width=SS)


def floor(d, color=None):
    color = DIM if color is None else color
    d.line([(0, 104 * SS), (W * SS, 104 * SS)], fill=color, width=SS)


def status_bar(d, title):
    d.rectangle([0, 0, W * SS, 11 * SS], fill=BG)
    text(d, (4, 1), title, SEC, 8, True)
    # battery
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
        d.line([(cx)*s, (cy - r) * s, (cx + r * 0.65) * s, (cy - r * 0.4) * s], fill=color, width=w)
        d.line([(cx + r * 0.65) * s, (cy - r * 0.4) * s, (cx - r * 0.55) * s, (cy + r * 0.4) * s], fill=color, width=w)
        d.line([(cx - r * 0.55) * s, (cy + r * 0.4) * s, (cx + r * 0.65) * s, (cy + r) * s], fill=color, width=w)
    elif name == "rf":
        d.line([(cx)*s, (cy + r) * s, cx * s, (cy - r * 0.2) * s], fill=color, width=max(1, int(1.5 * s)))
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
        d.arc([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], 40, 320, fill=color, width=max(1, int(2 * s)))
        text(d, (cx + r * 0.2, cy - r * 0.8), "z", color, 8)
    elif name == "flip":
        d.rectangle([(cx - r * 0.45) * s, (cy - r) * s, (cx + r * 0.45) * s, (cy + r) * s],
                    outline=color, width=max(1, int(1.3 * s)))
        d.line([(cx - r * 1.1) * s, cy * s, (cx - r * 0.7) * s, cy * s], fill=color, width=max(1, s))
        d.polygon([((cx - r * 1.1) * s, cy * s), ((cx - r * 0.85) * s, (cy - r * 0.25) * s),
                   ((cx - r * 0.85) * s, (cy + r * 0.25) * s)], fill=color)


def screen_boot_walk():
    img, d = cat_screen()
    floor(d, CAT_DIM)
    stars(d)
    paste_cat(img, "CAT_WALK1", 88, 36)
    return img


def screen_boot_play():
    img, d = cat_screen()
    floor(d, CAT_DIM)
    stars(d)
    paste_cat(img, "CAT_PLAY3", 88, 36)
    ball(d, 170, 92, 5, sec=CAT_SEC, dim=CAT_DIM, white=WHITE, glow=(26, 11, 46))
    return img


def screen_boot_logo():
    img, d = cat_screen()
    stars(d)
    cx, cy = 120, 64
    for r in range(50, 26, -3):
        rr = 20 + (50 - r) * 3
        bb = 30 + (50 - r) * 2
        circle(d, cx, cy, r, (rr, 0, bb))
    for i in range(10):
        a = i * 0.6283
        px = cx + math.cos(a) * 56
        py = cy + math.sin(a) * 46
        circle(d, px, py, 2 if i % 3 == 0 else 1, CAT_SEC if i % 2 else CAT_PRI)
    paste_cat(img, "CAT_SIT", cx - 32, cy - 32)
    return img


def screen_home_grid():
    img, d = new_screen()
    status_bar(d, "DeepKit")
    items = [("wifi", "WiFi"), ("bt", "Bluetooth"), ("rf", "RF"), ("nrf", "NRF24"),
             ("ir", "IR"), ("rfid", "RFID"), ("files", "Files"), ("nyx", "Nyx"), ("system", "System")]
    cols, rows = 3, 3
    x0, y0, bottom = 8, 14, 14
    cw, ch = (W - 2 * x0) / cols, (H - y0 - bottom) / rows
    sel = 4
    for idx, (icon, label) in enumerate(items):
        c = idx % cols
        r = idx // cols
        cell_x = x0 + cw * c
        cell_y = y0 + ch * r
        cx = cell_x + cw / 2
        cy = cell_y + ch * 0.34
        if idx == sel:
            d.rounded_rectangle([(cell_x + 2) * SS, (cell_y + 2) * SS,
                                 (cell_x + cw - 2) * SS, (cell_y + ch - 2) * SS],
                                radius=4 * SS, outline=PRI, width=max(1, int(1.5 * SS)))
        draw_icon(d, icon, cx, cy, 5.5, PRI if idx == sel else SEC)
        text_center(d, cell_y + ch * 0.72, label, SEC, 5.5, idx == sel)
    d.rectangle([(W - 3) * SS, 15 * SS, (W - 1) * SS, 55 * SS], fill=DIM)
    d.rectangle([(W - 3) * SS, 15 * SS, (W - 1) * SS, 32 * SS], fill=PRI)
    text_center(d, H - 9, "M5 next   Side prev   Hold back", SEC, 7)
    return img


def screen_nyx_idle():
    img, d = cat_screen()
    floor(d, CAT_DIM)
    stars(d)
    paste_cat(img, "CAT_WALK1", 88, 36)
    ball(d, 164, 92, 4, sec=CAT_SEC, dim=CAT_DIM, white=WHITE, glow=(26, 11, 46))
    glyphs(d, CAT_SEC, CAT_BG)
    return img


def screen_nyx_play():
    img, d = cat_screen()
    floor(d, CAT_DIM)
    stars(d)
    paste_cat(img, "CAT_PLAY1", 88, 36)
    ball(d, 166, 90, 4, sec=CAT_SEC, dim=CAT_DIM, white=WHITE, glow=(26, 11, 46))
    glyphs(d, CAT_SEC, CAT_BG)
    return img


def screen_nyx_sleep():
    img, d = cat_screen()
    floor(d, CAT_DIM)
    stars(d)
    paste_cat(img, "CAT_SLEEP", 88, 36)
    glyphs(d, CAT_SEC, CAT_BG)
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
    img, d = new_screen()
    status_bar(d, "Deep Sleep")
    draw_icon(d, "sleep", W / 2, 50, 18, SEC)
    text_center(d, 78, "30 s idle -> deep sleep", SEC, 9, True)
    text_center(d, 91, "CPU off, radios off", SEC, 8)
    text_center(d, 104, "wake: M5 or Side button", SEC, 8)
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
        ("deepkit_boot_walk", screen_boot_walk()),
        ("deepkit_boot_play", screen_boot_play()),
        ("deepkit_boot_logo", screen_boot_logo()),
        ("deepkit_home_grid", screen_home_grid()),
        ("deepkit_nyx_idle", screen_nyx_idle()),
        ("deepkit_nyx_play", screen_nyx_play()),
        ("deepkit_nyx_sleep", screen_nyx_sleep()),
        ("deepkit_epson", screen_epson()),
        ("deepkit_webui", screen_webui()),
        ("deepkit_system", screen_system()),
        ("deepkit_deep_sleep", screen_sleep_info()),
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
    capfont = ImageFont.truetype(FONT, 11)
    for i, ((name, _), img) in enumerate(zip(screens, saved)):
        c = i % cols
        r = i // cols
        x = pad + c * (W + pad)
        y = pad + r * (H + pad + cap)
        sheet.paste(img, (x, y))
        sd.rectangle([x - 1, y - 1, x + W, y + H], outline=(45, 70, 100), width=1)
        sd.text((x, y + H + 3), name.replace("deepkit_", "").replace("_", " "), font=capfont, fill=(150, 190, 220))
    sheet.save(os.path.join(outdir, "deepkit_preview.png"))
    print("wrote", len(saved) + 1, "images to", outdir)


if __name__ == "__main__":
    main()
