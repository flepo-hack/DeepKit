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
BG = (10, 18, 32)
PRI = (34, 211, 238)
SEC = (125, 211, 252)
DIM = (30, 58, 95)
WHITE = (230, 245, 255)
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


ART = parse_art(os.path.join(ROOT, "src/core/deepkit_art.h"))


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size * SS)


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


def draw_art(d, lines, y, color, size=9):
    f = font(size)
    adv = d.textlength("M", font=f)
    maxw = max(len(l) for l in lines)
    x0 = (W * SS - maxw * adv) / 2
    lh = size * 1.06 * SS
    for i, l in enumerate(lines):
        d.text((x0, y * SS + i * lh), l, font=f, fill=color)


def status_bar(d, title):
    d.rectangle([0, 0, W * SS, 11 * SS], fill=(15, 26, 44))
    text(d, (4, 1), title, PRI, 8, True)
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


def screen_boot_blink():
    img, d = new_screen()
    text_center(d, H / 2 - 20, "DeepKit", PRI, 32, True)
    return img


def screen_boot_hiss():
    img, d = new_screen()
    draw_art(d, ART["CAT_HISS2"], 40, PRI, 10)
    text_center(d, H - 22, "HSSS!", SEC, 11, True)
    return img


def screen_boot_logo():
    img, d = new_screen()
    text_center(d, 6, "DeepKit", PRI, 20, True)
    draw_art(d, ART["CAT_LOGO"], 42, PRI, 9)
    text_center(d, H - 18, "M5Stack Stick S3 firmware", SEC, 8)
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
        text_center(d, cell_y + ch * 0.66, label, PRI if idx == sel else SEC, 6.5, idx == sel)
    d.rectangle([(W - 3) * SS, 15 * SS, (W - 1) * SS, 55 * SS], fill=DIM)
    d.rectangle([(W - 3) * SS, 15 * SS, (W - 1) * SS, 32 * SS], fill=PRI)
    text_center(d, H - 9, "M5 next   Side prev   Hold back", SEC, 7)
    return img


def screen_nyx(frame, hint, top="Nyx"):
    img, d = new_screen()
    status_bar(d, top)
    draw_art(d, ART[frame], 30, PRI, 10)
    text_center(d, H - 16, hint, SEC, 8)
    return img


def screen_system():
    img, d = new_screen()
    status_bar(d, "System")
    rows = [("clock", "Clock"), ("bright", "Brightness"), ("sleep", "Deep Sleep"),
            ("flip", "Flip Screen"), (None, "Display & UI"), (None, "System Config"),
            (None, "Power"), (None, "About"), (None, "Main Menu")]
    y = 17
    sel = 2
    for i, (icon, label) in enumerate(rows):
        if i == sel:
            d.rectangle([6 * SS, (y - 1) * SS, (W - 6) * SS, (y + 11) * SS], fill=(22, 46, 70))
        if icon:
            draw_icon(d, icon, 16, y + 5, 5, PRI if i == sel else SEC)
        text(d, (27 if icon else 12, y), label, PRI if i == sel else SEC, 8, i == sel)
        y += 13
    return img


def screen_sleep_info():
    img, d = new_screen()
    status_bar(d, "Deep Sleep")
    draw_icon(d, "sleep", W / 2, 50, 18, PRI)
    text_center(d, 78, "30 s idle -> deep sleep", PRI, 9, True)
    text_center(d, 91, "0.02 mA in deep sleep", SEC, 8)
    text_center(d, 104, "wake: M5 or Side button", SEC, 8)
    return img


def main():
    outdir = os.path.join(ROOT, "screenshots")
    os.makedirs(outdir, exist_ok=True)
    screens = [
        ("deepkit_boot_blink", screen_boot_blink()),
        ("deepkit_boot_hiss", screen_boot_hiss()),
        ("deepkit_boot_logo", screen_boot_logo()),
        ("deepkit_home_grid", screen_home_grid()),
        ("deepkit_nyx_idle", screen_nyx("CAT_IDLE1", "M5 Play  Side Sleep  Hold Back")),
        ("deepkit_nyx_play", screen_nyx("CAT_PLAY2", "playing with the hairball...")),
        ("deepkit_nyx_sleep", screen_nyx("CAT_SLEEP2", "zzz...")),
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
    rows = 3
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
