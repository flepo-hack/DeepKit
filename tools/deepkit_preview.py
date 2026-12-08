#!/usr/bin/env python3
"""Render DeepKit screens on the host.

The layouts, palette and icon bitmaps mirror the firmware (src/core/deepkit_ui.cpp,
src/core/display.cpp and the generated src/core/deepkit_icons_data.h). The
pictures are host renders, not hardware captures, but every element that is
drawn here has a matching C++ call.

Run:  /usr/local/bin/python3 tools/deepkit_preview.py
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_icons
import gen_cat_sprite as cat_sprite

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
PRI = (189, 0, 255)  # bruceConfig.priColor default 0xB81F
WHITE = (240, 245, 255)
DIM = (90, 105, 135)
DIM2 = (55, 65, 90)
YELLOW = (255, 220, 110)
RED = (255, 80, 80)
CREAM = (255, 240, 220)
INK = (8, 16, 20)
WINDOW = (11, 16, 32)
CITY = (18, 26, 48)
MOON = (255, 250, 220)

# Layout constants (must match deepkit_ui.cpp)
HEADER_H = 18
FOOT_Y = 120
WIN_X, WIN_Y, WIN_W, WIN_H = 8, 28, 42, 58
DESK_Y = 104
LAP_LX, LAP_RX = 62, 178
LAP_LTY, LAP_RTY = 38, 40
LAP_LBY, LAP_RBY = 98, 102
SCR_LX, SCR_RX = 68, 174
SCR_LTY, SCR_RTY = 44, 45
SCR_LBY, SCR_RBY = 94, 96
TERM_X, TERM_Y, TERM_COLS, TERM_ROWS, TERM_LH = 69, 53, 17, 5, 8
BASE_LX, BASE_RX = 52, 200
BASE_LTY, BASE_RTY = 96, 98
BASE_LBY, BASE_RBY = 102, 106
CAT_X, CAT_Y = 165, 41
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
        "files": "folder", "tools": "tools", "hardware": "tools", "pin tools": "chip",
        "extras": "grid", "nyx": "cat", "cat": "cat",
        "system": "system", "all apps": "grid", "apps": "grid", "ble": "bluetooth",
        "bluetooth": "bluetooth",
    }
    if l in exact:
        return exact[l]
    for key, name in (
        ("i2c", "chip"), ("spi", "chip"), ("jtag", "chip"),
        ("serial", "terminal"), ("console", "terminal"), ("terminal", "terminal"),
        ("measure", "power"), ("voltage", "power"), ("multimeter", "power"),
        ("qr", "grid"), ("shark", "star"), ("game", "star"),
        ("key reader", "rfid"), ("ibutton", "rfid"),
    ):
        if key in l:
            return name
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


def draw_desk(d):
    rect(d, 0, DESK_Y, W, FOOT_Y - DESK_Y, DESK)
    line(d, 0, DESK_Y, W, DESK_Y, EDGE)
    rect(d, 0, FOOT_Y - 5, W, 5, DESK2)
    line(d, 0, DESK_Y + 1, W, DESK_Y + 1, GREEN_DIM)


def _lerp_at(a, b, x, x0, x1):
    # Match C++ integer division (truncation toward zero), not Python floor.
    return a + int((x - x0) * (b - a) / (x1 - x0))


def screen_top_at(x):
    return _lerp_at(SCR_LTY, SCR_RTY, x, SCR_LX, SCR_RX)


def screen_bottom_at(x):
    return _lerp_at(SCR_LBY, SCR_RBY, x, SCR_LX, SCR_RX)


def base_top_at(x):
    return _lerp_at(BASE_LTY, BASE_RTY, x, BASE_LX, BASE_RX)


def base_bottom_at(x):
    return _lerp_at(BASE_LBY, BASE_RBY, x, BASE_LX, BASE_RX)


def lap_top_at(x):
    return _lerp_at(LAP_LTY, LAP_RTY, x, LAP_LX, LAP_RX)


def lap_bottom_at(x):
    return _lerp_at(LAP_LBY, LAP_RBY, x, LAP_LX, LAP_RX)


def draw_laptop(d):
    for x in range(LAP_LX, LAP_RX + 1):
        d.line([(s(x), s(lap_top_at(x))), (s(x), s(lap_bottom_at(x)))], fill=DESK2, width=SS)
    line(d, LAP_LX, LAP_LTY, LAP_RX, LAP_RTY, EDGE)
    line(d, LAP_LX, LAP_LBY, LAP_RX, LAP_RBY, EDGE)
    line(d, LAP_LX, LAP_LTY, LAP_LX, LAP_LBY, EDGE)
    line(d, LAP_RX, LAP_RTY, LAP_RX, LAP_RBY, EDGE)

    for x in range(SCR_LX, SCR_RX + 1):
        d.line([(s(x), s(screen_top_at(x))), (s(x), s(screen_bottom_at(x)))], fill=SCREEN, width=SS)
    for x in range(SCR_LX, SCR_RX + 1):
        y0 = screen_top_at(x)
        y1 = min(y0 + 8, screen_bottom_at(x))
        d.line([(s(x), s(y0)), (s(x), s(y1))], fill=SCREEN_BAR, width=SS)
    line(d, SCR_LX, SCR_LTY, SCR_RX, SCR_RTY, GREEN_DIM)
    line(d, SCR_LX, SCR_LBY, SCR_RX, SCR_RBY, GREEN_DIM)
    line(d, SCR_LX, SCR_LTY, SCR_LX, SCR_LBY, GREEN_DIM)
    line(d, SCR_RX, SCR_RTY, SCR_RX, SCR_RBY, GREEN_DIM)
    for i, c in enumerate((RED, YELLOW, GREEN)):
        x = SCR_LX + 4 + i * 4
        circle(d, x, screen_top_at(x) + 4, 1, c)
    text(d, SCR_LX + 18, screen_top_at(SCR_LX + 18) + 0.5, "nyx@deepkit", DIM, 5.6)
    rect(d, (LAP_LX + LAP_RX) // 2, LAP_LTY + 2, 1, 1, DIM)

    for x in range(BASE_LX, BASE_RX + 1):
        d.line([(s(x), s(base_top_at(x))), (s(x), s(base_bottom_at(x)))], fill=DESK2, width=SS)
    line(d, BASE_LX, BASE_LTY, BASE_RX, BASE_RTY, EDGE)
    line(d, BASE_LX, BASE_LBY, BASE_RX, BASE_RBY, EDGE)
    line(d, BASE_LX, BASE_LTY, BASE_LX, BASE_LBY, EDGE)
    line(d, BASE_RX, BASE_RTY, BASE_RX, BASE_RBY, EDGE)
    for row in range(2):
        for i in range(20):
            kx = BASE_LX + 6 + i * 7
            if kx + 4 > BASE_RX - 4:
                break
            rect(d, kx, base_top_at(kx) + 2 + row * 3, 4, 2, DIM)

# ---------------------------------------------------------------------------
# Terminal
# ---------------------------------------------------------------------------
def term_lines_for(frame=0):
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


def term_row_x(row):
    return TERM_X + row // 2


def draw_terminal(d, frame=0):
    lines = term_lines_for(frame)
    for i, ln in enumerate(lines):
        if not ln:
            continue
        text(d, term_row_x(i), TERM_Y + i * TERM_LH, ln, line_color(ln), 5.6)
    # Cursor
    cur = lines[-1] if lines else ""
    row = len(lines) - 1
    cx = term_row_x(row) + min(len(cur), TERM_COLS - 1) * 6
    cy = TERM_Y + row * TERM_LH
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


def draw_footer(d, rail=False):
    rect(d, 0, FOOT_Y, W, H - FOOT_Y, BG)
    y = FOOT_Y + 2
    gap = 7
    w1 = len("M5") * 6 + 8 + 4 + 4 * 6
    w2 = len("SIDE") * 6 + 8 + 4 + 4 * 6
    if rail:
        w3 = len("HOLD") * 6 + 8 + 4 + 2 * 6
        total = w1 + w2 + w3 + gap * 2
        x = (W - total) // 2
        x += draw_keycap(d, x, y, "M5", "next", GREEN) + gap
        x += draw_keycap(d, x, y, "SIDE", "prev", CYAN) + gap
        draw_keycap(d, x, y, "HOLD", "ok", MAGENTA)
    else:
        total = w1 + w2 + 9
        x = (W - total) // 2
        x += draw_keycap(d, x, y, "M5", "menu", GREEN) + 9
        draw_keycap(d, x, y, "SIDE", "back", CYAN)


def draw_rail(d, sel=0, x=W - RAIL_W - 4):
    y0, h = HEADER_H, FOOT_Y - HEADER_H
    rrect(d, x, y0, RAIL_W, h, 4, PANEL)
    rrect(d, x, y0, RAIL_W, h, 4, None, False, DIM2)
    rrect(d, x, y0, RAIL_W, 14, 4, PANEL2)
    text(d, x + 8, y0 + 3, "Categories", GREEN, 5.6)
    text_right(d, x + RAIL_W - 8, y0 + 3, "hold=ok", DIM, 5.6)
    labels = ["Wireless", "IR Remote", "Files", "Hardware", "Nyx", "System", "All apps"]
    ry = y0 + 16
    for i, label in enumerate(labels):
        chosen = i == sel
        if chosen:
            rrect(d, x + 3, ry - 1, RAIL_W - 6, 10, 3, PANEL2)
            rrect(d, x + 1, ry - 1, 3, 10, 1, GREEN)
        fg = GREEN if chosen else WHITE
        icon_color = GREEN if chosen else CYAN
        icon(d, icon_for_label(label), x + 6, ry, 10, icon_color)
        text(d, x + 20, ry + 1, label[:17], fg, 5.6)
        if chosen:
            line(d, x + RAIL_W - 10, ry + 2, x + RAIL_W - 7, ry + 5, GREEN)
            line(d, x + RAIL_W - 7, ry + 5, x + RAIL_W - 10, ry + 8, GREEN)
        ry += 10
    text_center(d, x + RAIL_W // 2, y0 + h - 11, "hold Side = close", DIM, 5.6)


# ---------------------------------------------------------------------------
# Screens
# ---------------------------------------------------------------------------
def home(frame=8, rail=False, rail_sel=0, message=None):
    img, d = new_screen()
    wall_rect(d, 0, HEADER_H, W, FOOT_Y - HEADER_H)
    draw_window(d)
    draw_desk(d)
    draw_laptop(d)
    d.ellipse([s(CAT_X + 12), s(DESK_Y - 1), s(CAT_X + 56), s(DESK_Y + 3)], fill=DIM2)
    draw_footer(d, rail)
    draw_header(d, message)
    draw_terminal(d, frame)

    blink = (frame % 28) in (18, 19)
    paw_up = (frame % 2) == 1
    sprite = cat_sprite.draw_cat(blink=blink, paw_up=paw_up)
    sprite = sprite.resize((cat_sprite.W * SS, cat_sprite.H * SS), Image.NEAREST)
    img.paste(sprite, (CAT_X * SS, CAT_Y * SS), sprite)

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
            rrect(d, box_x + 2, y, box_w - 4, 19, 4, (23, 30, 50))
            rrect(d, box_x + 2, y + 1, 3, 17, 1, PRI)
        border = PRI if sel else (38, 46, 66)
        rrect(d, box_x + 2, y, box_w - 4, 19, 4, None, False, border)
        badge_bg = (30, 38, 60) if sel else (18, 24, 40)
        rrect(d, box_x + 4, y + 2, 14, 14, 3, badge_bg)
        rrect(d, box_x + 4, y + 2, 14, 14, 3, None, False, border)
        icon(d, icon_for_label(label), box_x + 5, y + 3, 12, PRI if sel else CYAN)
        text(d, box_x + 24, y + 3, label[:30], PRI if sel else WHITE, 6.0)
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
        bg = (23, 30, 50) if sel else (18, 24, 40)
        border = PRI if sel else (38, 46, 66)
        rrect(d, x + 1, y + 1, cw - 2, ch - 2, 5, bg)
        rrect(d, x + 1, y + 1, cw - 2, ch - 2, 5, None, False, border)
        if sel:
            rect(d, x + 5, y + 2, cw - 10, 2, PRI)
        icon_center(d, icon_for_label(label), x + cw // 2, y + 18, 26, PRI if sel else CYAN)
        text_center(d, x + cw // 2, y + ch - 12, label[:12], PRI if sel else WHITE, 5.6)
    text_center(d, W // 2, H - 9, "M5 next   Side prev", PRI, 5.4)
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
    text_center(d, W // 2, mid - 8, label, PRI, 12.0)
    line(d, W // 2 - sel_w // 2, mid + 11, W // 2 + sel_w // 2, mid + 11, PRI)
    for k in (1, 2):
        idx = (selected + k) % len(labels)
        text_center(d, W // 2, mid + k * 22 - 4, labels[idx], WHITE, 7.0)
    rect(d, W - 5, selected * H // len(labels), 5, H // len(labels), PRI)
    return img


def dialog(title, message, buttons=("No", "Yes")):
    img, d = new_screen()
    status_bar(d, title)
    text_center(d, W // 2, 38, message, WHITE, 8.0, True)
    n = len(buttons)
    bw = W // n - 12
    for i, b in enumerate(buttons):
        x = 6 + i * (W // n)
        rrect(d, x, 92, bw, 16, 8, PRI if i == n - 1 else None, i == n - 1, WHITE if i == n - 1 else PRI)
        text_center(d, x + bw // 2, 96, b, INK if i == n - 1 else PRI, 6.2)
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
    text_center(d, W // 2, 110, "sleeping in 2", PRI, 6.2)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    shots = [
        ("deepkit_boot", boot()),
        ("deepkit_home_typing", home(8)),
        ("deepkit_rail", home(8, rail=True, rail_sel=4)),
        ("deepkit_grid", grid_menu(["Wireless", "IR Remote", "Files", "Hardware", "Nyx", "System"], 4)),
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
