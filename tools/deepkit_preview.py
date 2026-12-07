#!/usr/bin/env python3
"""Render DeepKit screens on the host.

The layouts, palette and icon bitmaps mirror the firmware (src/core/deepkit_ui.cpp,
src/core/display.cpp and the generated src/core/deepkit_icons_data.h). The
pictures are host renders, not hardware captures, but every element that is
drawn here has a matching C++ call.

Run:  /usr/local/bin/python3 tools/deepkit_preview.py
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_icons

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "screenshots")
W, H = 240, 135
SS = 4

# Palette (same RGB values as the RGB565 constants in deepkit_ui.cpp)
BG = (7, 10, 20)
WALL = (11, 16, 32)
WALL_DOT = (20, 28, 52)
PANEL = (14, 20, 38)
PANEL2 = (20, 28, 52)
DESK = (24, 20, 34)
DESK2 = (40, 34, 56)
EDGE = (90, 105, 135)
SCREEN = (3, 8, 12)
SCREEN_BAR = (20, 28, 52)
GREEN = (90, 255, 150)
GREEN_DIM = (40, 170, 100)
CYAN = (80, 230, 255)
MAGENTA = (255, 70, 150)
PINK = (255, 150, 190)
WHITE = (240, 245, 255)
DIM = (90, 105, 135)
DIM2 = (55, 65, 90)
ORANGE = (255, 170, 70)
YELLOW = (255, 220, 110)
RED = (255, 80, 80)
FUR = (210, 180, 255)
FUR_LIGHT = (235, 255, 255)
FUR2 = (160, 130, 220)
FUR3 = (120, 90, 180)
CREAM = (255, 240, 220)
INK = (8, 16, 20)
EYE = (90, 255, 150)
WINDOW = (11, 16, 32)
CITY = (18, 26, 48)
MOON = (255, 250, 220)
WOOD = (60, 40, 50)

# Layout constants (must match deepkit_ui.cpp)
HEADER_H = 18
FOOT_Y = 120
WIN_X, WIN_Y, WIN_W, WIN_H = 8, 28, 42, 58
DESK_Y = 104
LAP_X, LAP_Y, LAP_W, LAP_H = 62, 36, 116, 64
SCR_X, SCR_Y, SCR_W, SCR_H = 66, 40, 108, 56
TERM_X, TERM_Y, TERM_COLS, TERM_ROWS, TERM_LH = 69, 50, 17, 5, 8
BASE_X, BASE_Y, BASE_W, BASE_H = 54, 100, 132, 8
HEAD_X, HEAD_Y = 120, 21
RAIL_W = 132

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

SOURCE = [
    "$ ssh nyx@deepkit", "> ./hack --cat", "[ok] wifi DeepKit", "[ok] bt nyx-0x1f",
    "[ok] ir 8355", "loading payload", "####------ 42%", "########-- 84%",
    "########## 100%", "ACCESS GRANTED", "$ echo purr", "purr",
    "$ cat secrets", "nyan nyan nyan", "$ ./nyx --type", "typing...",
    "$ git commit -m", "[main 0xcat] meow", "$ exit", "connection closed",
]

_ICON_CACHE = {}


def icon_rows(name):
    if name not in _ICON_CACHE:
        _ICON_CACHE[name] = gen_icons.make(name)
    return _ICON_CACHE[name]


def icon_for_label(label):
    l = label.lower()
    exact = {
        "wireless": "wifi", "wi-fi": "wifi", "ir remote": "ir", "ir": "ir",
        "files": "folder", "tools": "tools", "nyx": "cat", "cat": "cat",
        "system": "system", "all apps": "grid", "apps": "grid", "ble": "bluetooth",
        "bluetooth": "bluetooth",
    }
    if l in exact:
        return exact[l]
    checks = [
        ("nrf", "nrf24"), ("lora", "lora"), ("rfid", "rfid"), ("mifare", "rfid"),
        ("nfc", "rfid"), ("gps", "gps"), ("location", "gps"), ("ethernet", "ethernet"),
        (" lan", "ethernet"), ("projector", "projector"), ("epson", "projector"),
        ("shutdown", "power"), ("power off", "power"), ("ir ", "ir"), ("infrared", "ir"),
        ("remote", "ir"), ("tv-b-gone", "ir"), ("tvbgone", "ir"), ("tv", "tv"),
        ("hdmi", "tv"), ("video", "tv"), ("fm", "fm"), ("radio", "fm"),
        ("wifi", "wifi"), ("network", "wifi"), ("web", "web"), ("script", "script"),
        ("javascript", "script"), ("interpreter", "script"), (" js", "script"),
        ("sd", "sd"), ("file", "folder"), ("littlefs", "folder"), ("folder", "folder"),
        ("clock", "clock"), ("time", "clock"), ("rtc", "clock"), ("bright", "brightness"),
        ("sun", "brightness"), ("battery", "battery"), ("charge", "battery"),
        ("sleep", "sleep"), ("idle", "sleep"), ("deep", "sleep"), ("power", "power"),
        ("system", "system"), ("config", "system"), ("setting", "system"),
        ("flip", "tv"), ("screen", "tv"), ("display", "tv"), ("theme", "system"), ("color", "system"),
        ("about", "info"), ("info", "info"), ("version", "info"), ("back", "back"),
        ("exit", "back"), ("return", "back"), ("keyboard", "keyboard"),
        ("volume", "speaker"), ("sound", "speaker"), ("speaker", "speaker"),
        ("mic", "mic"), ("chip", "chip"), ("esp", "chip"), ("cpu", "chip"),
        ("shield", "shield"), ("secure", "shield"), ("search", "search"),
        ("scan", "search"), ("sniff", "search"), ("download", "download"),
        ("save", "download"), ("export", "download"), ("upload", "upload"),
        ("flash", "upload"), ("update", "upload"), ("firmware", "upload"),
        ("install", "upload"), ("warning", "warning"), ("error", "warning"),
        ("alert", "warning"), ("check", "check"), ("success", "check"),
        ("done", "check"), ("heart", "heart"), ("star", "star"), ("link", "link"),
        ("connect", "link"), ("pair", "link"), ("usb", "usb"), ("serial", "usb"),
        ("up", "up"), ("down", "down"), ("left", "left"), ("right", "right"),
        ("enter", "ok"), ("ok", "ok"), ("select", "ok"), ("confirm", "ok"),
        ("menu", "menu"), ("option", "menu"),
    ]
    for needle, icon in checks:
        if needle in l:
            return icon
    return "dot"


def s(v):
    return int(round(v * SS))


def font(size, bold=False):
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


def new_screen(bg=BG):
    img = Image.new("RGB", (W * SS, H * SS), bg)
    return img, ImageDraw.Draw(img)


def finish(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.resize((W, H), Image.LANCZOS).save(os.path.join(OUT, name + ".png"))


def text(d, x, y, value, color, size=6.3, bold=False):
    d.text((s(x), s(y)), value, font=font(size, bold), fill=color)


def text_center(d, cx, y, value, color, size=6.3, bold=False):
    d.text((s(cx), s(y)), value, font=font(size, bold), fill=color, anchor="ma")


def text_right(d, x, y, value, color, size=6.3, bold=False):
    d.text((s(x), s(y)), value, font=font(size, bold), fill=color, anchor="ra")


def line(d, x0, y0, x1, y1, color, width=1):
    d.line([s(x0), s(y0), s(x1), s(y1)], fill=color, width=max(1, int(width * SS)))


def rect(d, x, y, w, h, color, fill=True):
    if fill:
        d.rectangle([s(x), s(y), s(x + w) - 1, s(y + h) - 1], fill=color)
    else:
        d.rectangle([s(x), s(y), s(x + w) - 1, s(y + h) - 1], outline=color, width=max(1, SS // 2))


def rrect(d, x, y, w, h, r, color, fill=True, outline=None):
    d.rounded_rectangle(
        [s(x), s(y), s(x + w) - 1, s(y + h) - 1],
        radius=s(r),
        fill=color if fill else None,
        outline=outline,
        width=max(1, SS // 2) if outline else 0,
    )


def ellipse(d, cx, cy, rx, ry, color):
    d.ellipse([s(cx - rx), s(cy - ry), s(cx + rx), s(cy + ry)], fill=color)


def circle(d, cx, cy, r, color):
    ellipse(d, cx, cy, r, r, color)


def tri(d, pts, color):
    d.polygon([(s(x), s(y)) for x, y in pts], fill=color)


def icon(d, name, x, y, size, color):
    rows = icon_rows(name)
    for dy in range(size):
        sy = dy * 16 // size
        bits = rows[sy]
        run = None
        for dx in range(size + 1):
            sx = dx * 16 // size
            on = dx < size and (bits & (1 << (15 - sx)))
            if on and run is None:
                run = dx
            elif not on and run is not None:
                d.rectangle([s(x + run), s(y + dy), s(x + dx) - 1, s(y + dy + 1) - 1], fill=color)
                run = None


def icon_center(d, name, cx, cy, size, color):
    icon(d, name, cx - size // 2, cy - size // 2, size, color)


# ---------------------------------------------------------------------------
# Room
# ---------------------------------------------------------------------------
def wall_rect(d, x, y, w, h):
    rect(d, x, y, w, h, WALL)
    start_y = ((y + 3) // 8) * 8 + 4
    yy = start_y
    while yy < y + h:
        xx = ((x + 3) // 8) * 8 + 4
        while xx < x + w:
            rect(d, xx, yy, 1, 1, WALL_DOT)
            xx += 8
        yy += 8


def window_inner(d, now=0):
    ix, iy, iw, ih = WIN_X + 3, WIN_Y + 3, WIN_W - 6, WIN_H - 6
    rect(d, ix, iy, iw, ih, WINDOW)
    circle(d, ix + iw - 11, iy + 13, 5, MOON)
    circle(d, ix + iw - 8, iy + 11, 4, WINDOW)
    for px, py in ((ix + 7, iy + 9), (ix + 15, iy + 18), (ix + 24, iy + 7)):
        rect(d, px, py, 1, 1, CREAM)
    skyline = [8, 14, 6, 18, 11, 16, 7, 13, 9]
    for i, bh in enumerate(skyline):
        bx = ix + 2 + i * 4
        rect(d, bx, iy + ih - bh, 4, bh, CITY)
        rect(d, bx + 1, iy + ih - bh + 3, 1, 1, YELLOW)
        rect(d, bx + 3, iy + ih - bh + 7, 1, 1, YELLOW)
    for i in range(4):
        rx = ix + 4 + (i * 9 + int(now / 90) + i * 3) % (iw - 6)
        ry = iy + 4 + (int(now / 70) + i * 17) % (ih - 16)
        rect(d, rx, ry, 1, 4, CYAN)


def draw_window(d):
    rrect(d, WIN_X - 1, WIN_Y - 1, WIN_W + 2, WIN_H + 2, 3, DESK2)
    rect(d, WIN_X + 1, WIN_Y + 1, WIN_W - 2, WIN_H - 2, WINDOW)
    window_inner(d)
    rect(d, WIN_X + WIN_W // 2 - 1, WIN_Y + 1, 2, WIN_H - 2, DESK2)
    rect(d, WIN_X + 1, WIN_Y + WIN_H // 2 - 1, WIN_W - 2, 2, DESK2)
    rrect(d, WIN_X - 1, WIN_Y - 1, WIN_W + 2, WIN_H + 2, 3, None, False, EDGE)


def draw_shelf(d):
    x, y, w = 196, 30, 40
    rect(d, x, y, w, 2, DESK2)
    for i, c in enumerate((MAGENTA, CYAN, ORANGE, FUR2)):
        rect(d, x + 2 + i * 6, y - 9, 4, 9, c)
        line(d, x + 2 + i * 6, y - 9, x + 2 + i * 6, y, INK)
    rect(d, x + 30, y - 6, 6, 6, WOOD)
    line(d, x + 33, y - 6, x + 33, y - 12, GREEN_DIM)
    line(d, x + 33, y - 9, x + 30, y - 11, GREEN)
    line(d, x + 33, y - 8, x + 36, y - 10, GREEN)


def draw_note(d):
    x, y, w, h = 8, 90, 28, 14
    rect(d, x, y, w, h, CREAM)
    rect(d, x, y, w, h, DIM, False)
    rect(d, x + w - 6, y, 6, 3, DESK2)
    text(d, x + 3, y + 1, "TODO", INK, 5.6)
    line(d, x + 3, y + 10, x + 23, y + 10, DIM)
    rect(d, x + 3, y + 6, 3, 3, INK, False)


def draw_desk(d):
    rect(d, 0, DESK_Y, W, FOOT_Y - DESK_Y, DESK)
    line(d, 0, DESK_Y, W, DESK_Y, EDGE)
    rect(d, 0, FOOT_Y - 5, W, 5, DESK2)
    line(d, 0, DESK_Y + 1, W, DESK_Y + 1, GREEN_DIM)


def draw_mug(d):
    x, y, w, h = 220, 98, 12, 12
    rrect(d, x, y, w, h, 2, WOOD)
    d.ellipse([s(x + w), s(y + 3), s(x + w + 6), s(y + 9)], outline=WOOD, width=SS)
    rect(d, x + 1, y + 2, w - 2, 2, DESK2)
    line(d, x + 1, y + 1, x + 1, y + h - 1, EDGE)


def draw_laptop(d):
    rrect(d, BASE_X, BASE_Y, BASE_W, BASE_H, 2, DESK2)
    line(d, BASE_X + 2, BASE_Y, BASE_X + BASE_W - 2, BASE_Y, EDGE)
    for row in range(2):
        for i in range(16):
            kx = BASE_X + 6 + i * 7
            if kx + 4 > BASE_X + BASE_W - 4:
                break
            rect(d, kx, BASE_Y + 2 + row * 3, 4, 2, DIM2)
    rrect(d, LAP_X, LAP_Y, LAP_W, LAP_H, 4, DESK2)
    rrect(d, LAP_X, LAP_Y, LAP_W, LAP_H, 4, None, False, EDGE)
    rect(d, SCR_X, SCR_Y, SCR_W, SCR_H, SCREEN)
    rect(d, SCR_X - 1, SCR_Y - 1, SCR_W + 2, SCR_H + 2, GREEN_DIM, False)
    rect(d, SCR_X, SCR_Y, SCR_W, 8, SCREEN_BAR)
    for i, c in enumerate((RED, YELLOW, GREEN)):
        circle(d, SCR_X + 4 + i * 4, SCR_Y + 4, 1, c)
    text(d, SCR_X + 18, SCR_Y + 0.5, "nyx@deepkit", DIM, 5.6)
    rect(d, LAP_X + LAP_W // 2, LAP_Y + 2, 1, 1, DIM)


# ---------------------------------------------------------------------------
# Nyx
# ---------------------------------------------------------------------------
def cat_head(d, mode="typing", blink=False, bob=0, pupil=0):
    hx, hy = HEAD_X, HEAD_Y + bob
    tri(d, [(hx - 18, hy - 5), (hx - 13, hy - 21), (hx - 2, hy - 9)], FUR3)
    tri(d, [(hx + 18, hy - 5), (hx + 13, hy - 21), (hx + 2, hy - 9)], FUR3)
    tri(d, [(hx - 16, hy - 7), (hx - 13, hy - 19), (hx - 4, hy - 10)], FUR)
    tri(d, [(hx + 16, hy - 7), (hx + 13, hy - 19), (hx + 4, hy - 10)], FUR)
    tri(d, [(hx - 13, hy - 9), (hx - 12, hy - 16), (hx - 7, hy - 11)], PINK)
    tri(d, [(hx + 13, hy - 9), (hx + 12, hy - 16), (hx + 7, hy - 11)], PINK)
    ellipse(d, hx, hy, 17, 16, FUR3)
    ellipse(d, hx, hy, 16, 15, FUR)
    ellipse(d, hx - 5, hy - 7, 10, 5, FUR_LIGHT)
    tri(d, [(hx - 16, hy + 4), (hx - 22, hy + 7), (hx - 15, hy + 9)], FUR2)
    tri(d, [(hx + 16, hy + 4), (hx + 22, hy + 7), (hx + 15, hy + 9)], FUR2)
    line(d, hx - 2, hy - 15, hx - 4, hy - 19, FUR_LIGHT)
    line(d, hx + 2, hy - 15, hx + 4, hy - 19, FUR_LIGHT)

    for side in (-1, 1):
        ex, ey = hx + side * 7, hy - 2
        if blink or mode == "sleep":
            line(d, ex - 4, ey, ex, ey + 1, INK)
            line(d, ex, ey + 1, ex + 4, ey, INK)
        elif mode == "pet":
            line(d, ex - 4, ey + 1, ex, ey - 2, INK)
            line(d, ex, ey - 2, ex + 4, ey + 1, INK)
        else:
            ellipse(d, ex, ey, 4, 5, EYE)
            ellipse(d, ex + pupil, ey + 1, 2, 3, INK)
            rect(d, ex + pupil - 1, ey - 2, 1, 1, WHITE)
            rect(d, ex + pupil + 1, ey + 3, 1, 1, GREEN_DIM)

    ellipse(d, hx - 4, hy + 6, 4, 3, CREAM)
    ellipse(d, hx + 4, hy + 6, 4, 3, CREAM)
    ellipse(d, hx, hy + 7, 5, 3, CREAM)
    tri(d, [(hx - 2, hy + 5), (hx + 2, hy + 5), (hx, hy + 7)], PINK)
    if mode == "burst":
        ellipse(d, hx, hy + 9, 3, 2, INK)
        tri(d, [(hx - 2, hy + 8), (hx, hy + 8), (hx - 1, hy + 10)], WHITE)
        tri(d, [(hx + 2, hy + 8), (hx, hy + 8), (hx + 1, hy + 10)], WHITE)
    else:
        line(d, hx, hy + 7, hx - 2, hy + 9, INK)
        line(d, hx, hy + 7, hx + 2, hy + 9, INK)

    line(d, hx - 8, hy + 5, hx - 20, hy + 2, CREAM)
    line(d, hx - 8, hy + 7, hx - 21, hy + 7, CREAM)
    line(d, hx - 8, hy + 9, hx - 20, hy + 12, CREAM)
    line(d, hx + 8, hy + 5, hx + 20, hy + 2, CREAM)
    line(d, hx + 8, hy + 7, hx + 21, hy + 7, CREAM)
    line(d, hx + 8, hy + 9, hx + 20, hy + 12, CREAM)

    if mode == "pet":
        ellipse(d, hx - 12, hy + 6, 4, 2, PINK)
        ellipse(d, hx + 12, hy + 6, 4, 2, PINK)

    rect(d, hx - 13, hy + 13, 26, 4, MAGENTA)
    rect(d, hx - 13, hy + 13, 26, 1, PINK)
    circle(d, hx, hy + 15, 1, YELLOW)


def draw_paw(d, x, y, lifted=False):
    py = y - (2 if lifted else 0)
    ellipse(d, x, py, 6, 4, FUR3)
    ellipse(d, x, py, 5, 3, FUR)
    for dx in (-3, 0, 3):
        line(d, x + dx, py + 1, x + dx, py + 3, FUR2)
    if lifted:
        rect(d, x - 4, py - 4, 1, 1, CYAN)
        rect(d, x + 4, py - 5, 1, 1, GREEN)


def draw_paws(d, mode="typing", tap=0):
    rect(d, 84, BASE_Y - 1, 72, 10, DESK2)
    line(d, 84, BASE_Y - 1, 156, BASE_Y - 1, EDGE)
    for row in range(2):
        for i in range(16):
            kx = BASE_X + 6 + i * 7
            if kx < 84 or kx + 4 > 156:
                continue
            rect(d, kx, BASE_Y + 2 + row * 3, 4, 2, DIM2)
    draw_paw(d, 98, BASE_Y + 3, tap == -1)
    draw_paw(d, 142, BASE_Y + 3, tap == 1)


def draw_tail(d, now=0):
    rect(d, 187, 84, 29, DESK_Y - 84, WALL)
    rect(d, 187, DESK_Y, 29, 8, DESK)
    line(d, 187, DESK_Y, 216, DESK_Y, GREEN_DIM)
    sway = math.sin(now * 0.0031) * 4
    px = [188, 196, 204, 211]
    py = [106, 101 + sway / 2, 94 - sway / 2, 89 + sway]
    for i in range(3):
        for step in range(9):
            x = px[i] + (px[i + 1] - px[i]) * step / 8
            y = py[i] + (py[i + 1] - py[i]) * step / 8
            circle(d, x, y, 3, FUR3)
    for i in range(3):
        for step in range(9):
            x = px[i] + (px[i + 1] - px[i]) * step / 8
            y = py[i] + (py[i + 1] - py[i]) * step / 8
            circle(d, x, y, 2, FUR2)
    circle(d, px[3], py[3], 3, FUR)
    circle(d, px[3] - 1, py[3] - 1, 1, FUR_LIGHT)


def draw_steam(d, now=0):
    rect(d, 219, 82, 20, 15, WALL)
    for k in range(2):
        for i in range(8):
            y = 95 - i * 2
            x = 224 + k * 5 + math.sin(now * 0.004 + i * 0.8 + k) * 2
            rect(d, x, y, 1, 1, DIM if i < 3 else WALL_DOT)


def draw_hearts(d, now=0):
    for i in range(3):
        t = (int(now / 12) + i * 70) % 120
        x = 96 + i * 18 + math.sin(t * 0.15) * 3
        y = 30 - t / 4
        if y < 2:
            continue
        for dx, dy in ((0, 0), (-1, -1), (1, -1), (0, 1), (-2, 0), (2, 0)):
            rect(d, x + dx, y + dy, 1, 1, PINK)


def draw_zzz(d, now=0):
    off = int(now / 300) % 3
    text(d, 146, 22 - off, "z", CYAN, 5.6)
    text(d, 154, 16 - off, "z", CYAN, 5.6)
    text(d, 162, 11 - off, "z", DIM, 5.6)


# ---------------------------------------------------------------------------
# Terminal
# ---------------------------------------------------------------------------
def term_lines_for(mode="typing", frame=0):
    if mode == "sleep":
        return []
    # Four finished lines plus the line currently being typed.
    base = (frame // 3) % len(SOURCE)
    lines = []
    for i in range(4):
        lines.append(SOURCE[(base + i) % len(SOURCE)])
    cur = SOURCE[(base + 4) % len(SOURCE)]
    typed = min(len(cur), 4 + (frame * 3) % max(1, len(cur)))
    lines.append(cur[:typed])
    return lines


def line_color(line):
    if line.startswith("$") or line.startswith(">"):
        return CYAN
    if line.startswith("[ok]"):
        return GREEN
    if line.startswith("ACCESS"):
        return YELLOW
    if line.startswith("loading") or line.startswith("#"):
        return GREEN_DIM
    return GREEN


def draw_terminal(d, mode="typing", frame=0):
    if mode == "sleep":
        text_center(d, SCR_X + SCR_W // 2, TERM_Y + 14, "zzz...", GREEN_DIM, 5.6)
        text_center(d, SCR_X + SCR_W // 2, TERM_Y + 26, "nyx is sleeping", DIM, 5.6)
        return
    if mode == "burst":
        glyphs = "01<>[]{}#$%&*+=/\\|"
        for row in range(TERM_ROWS):
            for col in range(TERM_COLS):
                if (int(frame) + row * 7 + col * 13) % 5 == 0:
                    continue
                g = glyphs[(row * 13 + col * 7 + frame) % len(glyphs)]
                text(d, TERM_X + col * 6, TERM_Y + row * TERM_LH, g, GREEN_DIM if (row + col) % 4 else GREEN, 5.6)
        return
    lines = term_lines_for(mode, frame)
    for i, ln in enumerate(lines):
        if not ln:
            continue
        text(d, TERM_X, TERM_Y + i * TERM_LH, ln, line_color(ln), 5.6)
    # Cursor
    cur = lines[-1] if lines else ""
    cx = TERM_X + min(len(cur), TERM_COLS - 1) * 6
    cy = TERM_Y + (len(lines) - 1) * TERM_LH
    rect(d, cx, cy, 5, 7, GREEN)


# ---------------------------------------------------------------------------
# Chrome
# ---------------------------------------------------------------------------
def draw_header(d, message=None, loc=42):
    rect(d, 0, 0, W, HEADER_H, BG)
    icon(d, "cat", 5, 2, 14, MAGENTA)
    text(d, 23, 0.5, "NYX", WHITE, 12.4, True)
    if message:
        text(d, 62, 6, message, GREEN, 5.6)
    else:
        text(d, 62, 6, "// DEEPKIT", DIM, 5.6)
    rect(d, W - 58, 2, 3, 3, GREEN)
    text(d, W - 52, 1, "ONLINE", GREEN_DIM, 5.6)
    text(d, W - 48, 9, "LOC", DIM, 5.6)
    text(d, W - 26, 9, "%04d" % loc, GREEN, 5.6)
    line(d, 0, HEADER_H - 1, W, HEADER_H - 1, DIM2)


def draw_keycap(d, x, y, key, action, color):
    kw = len(key) * 6 + 8
    rrect(d, x, y, kw, 10, 2, PANEL)
    rrect(d, x, y, kw, 10, 2, None, False, DIM2)
    text(d, x + 4, y + 1, key, color, 5.6)
    text(d, x + kw + 4, y + 1, action, DIM, 5.6)
    return kw + 4 + len(action) * 6


def draw_footer(d):
    rect(d, 0, FOOT_Y, W, H - FOOT_Y, BG)
    y = FOOT_Y + 2
    w1 = len("M5") * 6 + 8 + 4 + 4 * 6
    w2 = len("SIDE") * 6 + 8 + 4 + 3 * 6
    w3 = len("HOLD") * 6 + 8 + 4 + 4 * 6
    total = w1 + w2 + w3 + 14
    x = (W - total) // 2
    x += draw_keycap(d, x, y, "M5", "hack", GREEN) + 7
    x += draw_keycap(d, x, y, "SIDE", "pet", CYAN) + 7
    draw_keycap(d, x, y, "HOLD", "menu", MAGENTA)


def draw_rail(d, sel=0, x=W - RAIL_W - 4):
    y0, h = HEADER_H, FOOT_Y - HEADER_H
    rrect(d, x, y0, RAIL_W, h, 4, PANEL)
    rrect(d, x, y0, RAIL_W, h, 4, None, False, DIM2)
    rrect(d, x, y0, RAIL_W, 14, 4, PANEL2)
    text(d, x + 8, y0 + 3, "MENU", GREEN, 5.6)
    text_right(d, x + RAIL_W - 8, y0 + 3, "hold", DIM, 5.6)
    labels = ["Wireless", "IR Remote", "Files", "Tools", "Nyx", "System", "All apps"]
    ry = y0 + 16
    for i, label in enumerate(labels):
        chosen = i == sel
        if chosen:
            rrect(d, x + 3, ry - 1, RAIL_W - 6, 10, 3, GREEN)
            rect(d, x + 1, ry - 1, 2, 10, CYAN)
        fg = INK if chosen else WHITE
        icon_color = INK if chosen else CYAN
        icon(d, icon_for_label(label), x + 6, ry, 10, icon_color)
        text(d, x + 20, ry + 1, label[:17], fg, 5.6)
        if chosen:
            line(d, x + RAIL_W - 10, ry + 2, x + RAIL_W - 7, ry + 5, INK)
            line(d, x + RAIL_W - 7, ry + 5, x + RAIL_W - 10, ry + 8, INK)
        ry += 10
    text_center(d, x + RAIL_W // 2, y0 + h - 11, "M5 open   Side back", DIM, 5.6)


# ---------------------------------------------------------------------------
# Screens
# ---------------------------------------------------------------------------
def home(mode="typing", frame=8, rail=False, rail_sel=0, message=None):
    img, d = new_screen()
    wall_rect(d, 0, HEADER_H, W, FOOT_Y - HEADER_H)
    draw_window(d)
    draw_shelf(d)
    draw_note(d)
    draw_desk(d)
    draw_mug(d)
    draw_laptop(d)
    draw_footer(d)
    draw_header(d, message)
    draw_tail(d, frame * 80)
    draw_steam(d, frame * 80)
    draw_terminal(d, mode, frame)
    bob = 2 if mode == "sleep" else int(math.sin(frame * 0.18) * 1.4)
    cat_head(d, mode, blink=(mode == "sleep"), bob=bob, pupil=(frame % 3) - 1)
    draw_paws(d, mode, tap=(frame % 2) if mode == "typing" else 0)
    if mode == "pet":
        draw_hearts(d, frame * 80)
    if mode == "sleep":
        draw_zzz(d, frame * 80)
    if rail:
        draw_rail(d, rail_sel)
    return img


def status_bar(d, title="DEEPKIT"):
    rect(d, 0, 0, W, 14, BG)
    text(d, 6, 3, title, WHITE, 5.8, True)
    # battery pill
    x = W - 34
    rrect(d, x, 3, 22, 8, 2, None, False, DIM)
    rect(d, x + 22, 5, 2, 4, DIM)
    rect(d, x + 2, 5, 14, 4, GREEN)
    text(d, W - 8, 3, "82", GREEN, 5.0)
    line(d, 0, 13, W, 13, DIM2)


def list_menu(title, labels, selected=0, page=0, per=5):
    img, d = new_screen()
    status_bar(d, title)
    chunk = labels[page * per:(page + 1) * per]
    box_x, box_w = 10, W - 20
    y = 17
    for i, label in enumerate(chunk):
        sel = (i == selected)
        if sel:
            rrect(d, box_x + 2, y, box_w - 4, 19, 4, MAGENTA)
            rect(d, box_x + 2, y + 1, 2, 17, CYAN)
            line(d, box_x + 8, y + 1, box_x + box_w - 8, y + 1, (190, 40, 110))
        border = WHITE if sel else (110, 30, 90)
        rrect(d, box_x + 2, y, box_w - 4, 19, 4, None, False, border)
        badge_bg = MAGENTA if sel else (26, 32, 52)
        rrect(d, box_x + 4, y + 2, 14, 14, 3, badge_bg)
        if not sel:
            rrect(d, box_x + 4, y + 2, 14, 14, 3, None, False, border)
        icon(d, icon_for_label(label), box_x + 5, y + 3, 12, WHITE if sel else CYAN)
        text(d, box_x + 24, y + 3, label[:30], WHITE if sel else WHITE, 6.0)
        ax = box_x + box_w - 12
        ay = y + 10
        line(d, ax, ay - 3, ax + 3, ay, border)
        line(d, ax + 3, ay, ax, ay + 3, border)
        y += 20
    total = max(1, (len(labels) + per - 1) // per)
    if total > 1:
        text_right(d, W - 10, H - 10, "%d/%d" % (page + 1, total), DIM, 5.6)
    return img


def grid_menu(labels, selected=0):
    img, d = new_screen()
    status_bar(d, "DEEPKIT")
    cols, rows = 3, 2
    x0, y0 = 10, 18
    cw, ch = (W - 20) // cols, (H - 30) // rows
    for i, label in enumerate(labels[:6]):
        r, c = divmod(i, cols)
        x, y = x0 + c * cw, y0 + r * ch
        sel = i == selected
        bg = MAGENTA if sel else (26, 32, 52)
        border = WHITE if sel else (110, 30, 90)
        rrect(d, x + 1, y + 1, cw - 2, ch - 2, 5, bg)
        rrect(d, x + 1, y + 1, cw - 2, ch - 2, 5, None, False, border)
        if sel:
            rect(d, x + 5, y + 2, cw - 10, 2, CYAN)
        icon_center(d, icon_for_label(label), x + cw // 2, y + 18, 26, WHITE if sel else CYAN)
        text_center(d, x + cw // 2, y + ch - 12, label[:12], WHITE, 5.6)
    text_center(d, W // 2, H - 9, "M5 next   Side prev", MAGENTA, 5.4)
    return img


def carousel(title, labels, selected=0):
    img, d = new_screen()
    status_bar(d, title)
    mid = 72
    for k in (2, 1):
        idx = (selected - k) % len(labels)
        text_center(d, W // 2, mid - k * 22 - 4, labels[idx], WHITE, 7.0)
    label = labels[selected]
    sel_w = len(label) * 12
    card_w = min(W - 20, sel_w + 22)
    rrect(d, (W - card_w) // 2, mid - 11, card_w, 22, 5, (26, 32, 52))
    rect(d, (W - card_w) // 2 + 2, mid - 8, 2, 16, CYAN)
    text_center(d, W // 2, mid - 8, label, MAGENTA, 12.0)
    line(d, W // 2 - sel_w // 2, mid + 11, W // 2 + sel_w // 2, mid + 11, MAGENTA)
    for k in (1, 2):
        idx = (selected + k) % len(labels)
        text_center(d, W // 2, mid + k * 22 - 4, labels[idx], WHITE, 7.0)
    rect(d, W - 5, selected * H // len(labels), 5, H // len(labels), MAGENTA)
    return img


def dialog(title, message, buttons=("No", "Yes")):
    img, d = new_screen()
    status_bar(d, title)
    text_center(d, W // 2, 38, message, WHITE, 8.0, True)
    n = len(buttons)
    bw = W // n - 12
    for i, b in enumerate(buttons):
        x = 6 + i * (W // n)
        rrect(d, x, 92, bw, 16, 8, MAGENTA if i == n - 1 else None, i == n - 1, WHITE if i == n - 1 else MAGENTA)
        text_center(d, x + bw // 2, 96, b, INK if i == n - 1 else MAGENTA, 6.2)
    return img


def boot():
    img, d = new_screen()
    icon_center(d, "cat", W // 2, 50, 76, PANEL)
    icon_center(d, "cat", W // 2, 50, 64, MAGENTA)
    text_center(d, W // 2, 88, "DEEPKIT", WHITE, 12.4, True)
    text_center(d, W // 2, 108, "hacker cat firmware", DIM, 5.6)
    rrect(d, 34, 126, W - 68, 4, 1, None, False, DIM2)
    rect(d, 35, 127, int((W - 70) * 0.72), 2, GREEN)
    text_center(d, W // 2, 118, "booting nyx...", GREEN_DIM, 5.6)
    return img


def deep_sleep():
    img, d = new_screen()
    icon_center(d, "sleep", W // 2, 30, 32, CYAN)
    text_center(d, W // 2, 46, "Deep Sleep", WHITE, 12.4, True)
    text_center(d, W // 2, 70, "30 s idle -> deep sleep", GREEN, 5.8)
    text_center(d, W // 2, 84, "WiFi + Bluetooth off   LOC kept", DIM, 5.6)
    text_center(d, W // 2, 96, "wake: M5 or Side", DIM, 5.6)
    text_center(d, W // 2, 110, "sleeping in 2", MAGENTA, 6.2)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    shots = [
        ("deepkit_boot", boot()),
        ("deepkit_home_typing", home("typing", 8)),
        ("deepkit_home_burst", home("burst", 4, message="HACK MODE")),
        ("deepkit_home_pet", home("pet", 6, message="purr...")),
        ("deepkit_home_sleep", home("sleep", 2)),
        ("deepkit_rail", home("typing", 8, rail=True, rail_sel=4)),
        ("deepkit_grid", grid_menu(["Wireless", "IR Remote", "Files", "Tools", "Nyx", "System"], 4)),
        ("deepkit_list", list_menu("System", ["Clock", "Brightness", "Web UI", "Deep Sleep", "Flip Screen", "Display & UI", "Audio Config", "System Config", "Power"], 4)),
        ("deepkit_carousel", carousel("System", ["Clock", "Brightness", "Web UI", "Deep Sleep", "Flip Screen", "Display & UI", "System Config", "Power"], 2)),
        ("deepkit_dialog", dialog("Power", "Power Off Device?", ("No", "Yes"))),
        ("deepkit_deep_sleep", deep_sleep()),
    ]
    for name, img in shots:
        finish(img, name)
    print("wrote", len(shots), "screens to", OUT)


if __name__ == "__main__":
    main()
