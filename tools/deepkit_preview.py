#!/usr/bin/env python3
"""Render DeepKit screens on the host.

Nyx is rendered from the same generated glyph as the firmware
(tools/gen_nyx.py -> src/core/deepkit_nyx_data.cpp), with the same palette and
layout constants as src/core/deepkit_ui.cpp. These are host renders, not
hardware captures, but every element drawn here has a matching C++ call.

Run:  python3 tools/deepkit_preview.py
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_icons
import gen_nyx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "screenshots")
W, H = 240, 135
BOOT_W, BOOT_H = 135, 240
SS = 4


def rgb565(v):
    r = ((v >> 11) & 0x1F) * 255 // 31
    g = ((v >> 5) & 0x3F) * 255 // 63
    b = (v & 0x1F) * 255 // 31
    return (r, g, b)


# Palette used by the menu screens and the boot/home scene.
BG = (7, 10, 20)
PANEL = (14, 20, 38)
PANEL2 = (20, 28, 52)
DIM2 = (55, 65, 90)
DIM = (90, 105, 135)
GREEN = (90, 255, 150)
GREEN_DIM = (40, 170, 100)
CYAN = (80, 230, 255)
WHITE = (240, 245, 255)
RED = (255, 0, 0)
BLACK = (0, 0, 0)
PRI = (230, 57, 49)  # 0xE1C6, DeepKit red (not the old 0xB81F purple)
YELLOW = (255, 220, 110)
INK = (8, 16, 20)

# Exact firmware palette for the Nyx sprite and the boot/home chrome.
C_BG = rgb565(0x0042)
C_WHITE = rgb565(0xF7BF)
C_RED = rgb565(0xF800)
C_GREEN = rgb565(0x5FF2)
C_GREEN_DIM = rgb565(0x2D4C)
C_CYAN = rgb565(0x573F)
C_DIM = rgb565(0x5B50)
C_DIM2 = rgb565(0x320B)

NYX_PAL = {
    gen_nyx.BLACK: (0, 0, 0),
    gen_nyx.WHITE: C_WHITE,
}

# Layout constants (must match src/core/deepkit_ui.cpp)
FOOT_Y = 120
STAGE_TOP = 4
RAIL_W = 132
NYX_SCALE = 3
CAT_Y = 50
CAPTION_Y = 101
BOOT_CAT_Y = 58

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

_ICON_CACHE = {}


def icon_rows(name):
    if name not in _ICON_CACHE:
        _ICON_CACHE[name] = gen_icons.make(name)
    return _ICON_CACHE[name]


def nyx_rows():
    return gen_nyx.make()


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


def new_screen(w=W, h=H, bg=BG):
    img = Image.new("RGB", (w * SS, h * SS), bg)
    return img, ImageDraw.Draw(img)


def finish(img, name, w=W, h=H):
    os.makedirs(OUT, exist_ok=True)
    img.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, name + ".png"))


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
# Nyx glyph (35x30 line-art cat head from gen_nyx.py, drawn at NYX_SCALE)
# ---------------------------------------------------------------------------
def draw_nyx(d, cx, cy, scale=NYX_SCALE):
    rows = nyx_rows()
    x0 = cx - gen_nyx.W * scale // 2
    y0 = cy - gen_nyx.H * scale // 2
    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            if v == gen_nyx.NONE:
                continue
            px = x0 + x * scale
            py = y0 + y * scale
            d.rectangle([s(px), s(py), s(px + scale) - 1, s(py + scale) - 1], fill=NYX_PAL[v])


# ---------------------------------------------------------------------------
# Chrome
# ---------------------------------------------------------------------------
def draw_keycap(d, x, y, key, action, color):
    kw = len(key) * 6 + 8
    rrect(d, x, y, kw, 10, 2, PANEL)
    rrect(d, x, y, kw, 10, 2, None, False, DIM2)
    text(d, x + 4, y + 1, key, color, 5.6)
    text(d, x + kw + 4, y + 1, action, DIM, 5.6)
    return kw + 4 + len(action) * 6


def draw_footer(d, rail=False):
    rect(d, 0, FOOT_Y, W, H - FOOT_Y, C_BG)
    y = FOOT_Y + 2
    gap = 9
    w1 = len("M5") * 6 + 8 + 4 + 4 * 6
    w2 = len("SIDE") * 6 + 8 + 4 + 4 * 6
    if rail:
        w3 = len("HOLD") * 6 + 8 + 4 + 2 * 6
        total = w1 + w2 + w3 + gap * 2
        x = (W - total) // 2
        x += draw_keycap(d, x, y, "M5", "next", C_GREEN) + gap
        x += draw_keycap(d, x, y, "SIDE", "prev", C_CYAN) + gap
        draw_keycap(d, x, y, "HOLD", "ok", C_RED)
    else:
        total = w1 + w2 + gap
        x = (W - total) // 2
        x += draw_keycap(d, x, y, "M5", "menu", C_GREEN) + gap
        draw_keycap(d, x, y, "SIDE", "back", C_CYAN)


def draw_caption(d, cx, y):
    a, b = "DeepKit", "S3"
    wa, wb = len(a) * 6, len(b) * 6
    dot, gap = 3, 5
    x = cx - (wa + gap + dot + gap + wb) // 2
    text(d, x, y, a, C_WHITE, 5.6)
    rect(d, x + wa + gap, y + 3, dot, dot, C_RED)
    text(d, x + wa + gap + dot + gap, y, b, C_WHITE, 5.6)


def draw_hud(d, clock="12:30", battery=82, charging=False):
    text(d, 6, 2, clock, C_WHITE, 5.6)
    batt_x = W - 26
    rect(d, batt_x - 30, 1, 58, 11, C_BG)
    text_right(d, batt_x - 4, 2, "%d%%" % battery, C_CYAN if charging else C_WHITE, 5.6)
    rrect(d, batt_x, 2, 20, 10, 2, None, False, C_DIM)
    rect(d, batt_x + 20, 5, 2, 4, C_DIM)
    fill = (battery * 14 + 50) // 100
    if fill < 1 and battery > 0:
        fill = 1
    if fill:
        rect(d, batt_x + 3, 5, fill, 4, C_RED if (battery <= 15 and not charging) else C_GREEN)


def draw_rail(d, sel=0, x=W - RAIL_W - 4):
    y0, h = STAGE_TOP, FOOT_Y - STAGE_TOP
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
# Menu screens
# ---------------------------------------------------------------------------
def status_bar(d, title="DEEPKIT"):
    rect(d, 0, 0, W, 14, BG)
    text(d, 6, 3, title, WHITE, 5.8, True)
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


def deep_sleep():
    img, d = new_screen(bg=C_BG)
    draw_nyx(d, 48, 58, 2)
    text(d, 94, 16, "Deep Sleep", C_WHITE, 12.4, True)
    text(d, 94, 40, "30 s idle -> deep sleep", C_GREEN, 5.6)
    text(d, 94, 54, "WiFi + Bluetooth off", C_DIM, 5.6)
    text(d, 94, 66, "clock kept", C_DIM, 5.6)
    text(d, 94, 78, "wake: M5 or Side", C_DIM, 5.6)
    text_center(d, W // 2, 114, "M5 or Side = sleep now", C_DIM2, 5.6)
    text(d, 94, 94, "sleeping in 2", C_RED, 5.6)
    return img


# ---------------------------------------------------------------------------
# Boot and home
# ---------------------------------------------------------------------------
def boot():
    img, d = new_screen(BOOT_W, BOOT_H, C_BG)
    draw_nyx(d, BOOT_W // 2, BOOT_CAT_Y, NYX_SCALE)
    text_center(d, BOOT_W // 2, 112, "DEEPKIT", C_WHITE, 12.4, True)
    text_center(d, BOOT_W // 2, 132, "hacker cat firmware", C_DIM, 5.6)
    text_center(d, BOOT_W // 2, 148, "booting nyx...", C_GREEN_DIM, 5.6)
    rrect(d, 34, 162, BOOT_W - 68, 4, 1, None, False, C_DIM2)
    rect(d, 35, 163, int((BOOT_W - 70) * 0.72), 2, C_GREEN)
    return img


def home(rail=False, rail_sel=0, message=None, clock="12:30", battery=82, charging=False):
    img, d = new_screen(bg=C_BG)
    draw_nyx(d, W // 2, CAT_Y, NYX_SCALE)
    draw_caption(d, W // 2, CAPTION_Y)
    draw_footer(d, rail)
    draw_hud(d, clock=clock, battery=battery, charging=charging)
    if message:
        text_center(d, W // 2, 2, message, C_RED, 5.6)
    if rail:
        draw_rail(d, rail_sel)
    return img


def nyx_closeup():
    img = Image.new("RGBA", (124 * SS, 100 * SS), (*C_BG, 255))
    d = ImageDraw.Draw(img)
    draw_nyx(d, 62, 50, NYX_SCALE)
    return img


def _sheet_font(px, bold=False):
    for path in ((FONT_B, FONT) if bold else (FONT, FONT_B)):
        try:
            return ImageFont.truetype(path, px)
        except OSError:
            continue
    return ImageFont.load_default()


def review_sheet():
    """Compose the boot, home, rail, menus and deep-sleep renders into one sheet."""
    W_sheet = 760
    pad = 24
    title_h = 78
    cols = [135, 240, 240]
    gap = 20
    row_h = 135
    H_sheet = title_h + 2 * (row_h + 34) + pad
    sheet = Image.new("RGB", (W_sheet, H_sheet), (8, 11, 20))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 18), "DeepKit Nyx review", font=_sheet_font(24, True), fill=C_WHITE)
    d.text((pad, 50), "Host renders from the real firmware assets. Boot is 135x240 portrait; home, rail, menus and deep sleep are 240x135 landscape.",
           font=_sheet_font(12), fill=(150, 165, 190))
    x0, y0 = pad, title_h
    mid_x = x0 + cols[0] + gap + 10
    right_x = mid_x + cols[1] + gap

    def box(x, y, w, h):
        d.rounded_rectangle([x - 8, y - 4, x + w + 8, y + h + 34], radius=10,
                            fill=(14, 20, 34), outline=(38, 48, 72))

    box(x0, y0, cols[0], 240)
    sheet.paste(boot().resize((BOOT_W, BOOT_H), Image.LANCZOS), (x0, y0 + 4))
    d.text((x0, y0 + 250), "boot - 135x240", font=_sheet_font(12), fill=(210, 220, 240))

    tiles = [
        (home(), mid_x, y0, "home - 240x135"),
        (home(rail=True, rail_sel=4), mid_x, y0 + row_h + 34, "rail - 240x135"),
        (grid_menu(["Wireless", "IR Remote", "Files", "Hardware", "Nyx", "System"], 4), right_x, y0, "all apps - 240x135"),
        (deep_sleep(), right_x, y0 + row_h + 34, "deep sleep - 240x135"),
    ]
    for img, x, y, cap in tiles:
        box(x, y, cols[1], row_h)
        sheet.paste(img.resize((W, H), Image.LANCZOS), (x, y + 2))
        d.text((x, y + row_h + 10), cap, font=_sheet_font(12), fill=(210, 220, 240))
    os.makedirs(OUT, exist_ok=True)
    sheet.save(os.path.join(OUT, "deepkit_boot_review.png"))


def main():
    os.makedirs(OUT, exist_ok=True)
    shots = [
        ("deepkit_boot", boot(), BOOT_W, BOOT_H),
        ("deepkit_home", home(), W, H),
        ("deepkit_rail", home(rail=True, rail_sel=4), W, H),
        ("deepkit_grid", grid_menu(["Wireless", "IR Remote", "Files", "Hardware", "Nyx", "System"], 4), W, H),
        ("deepkit_list", list_menu("System", ["Clock", "Brightness", "Web UI", "Deep Sleep", "Flip Screen", "Display & UI", "Audio Config", "System Config", "Power"], 4), W, H),
        ("deepkit_carousel", carousel("System", ["Clock", "Brightness", "Web UI", "Deep Sleep", "Flip Screen", "Display & UI", "System Config", "Power"], 2), W, H),
        ("deepkit_dialog", dialog("Power", "Power Off Device?", ("No", "Yes")), W, H),
        ("deepkit_deep_sleep", deep_sleep(), W, H),
        ("deepkit_nyx", nyx_closeup(), 124 * SS, 100 * SS),
    ]
    for name, img, w, h in shots:
        finish(img, name, w, h)
    review_sheet()
    print("wrote", len(shots), "screens + deepkit_boot_review.png to", OUT)


if __name__ == "__main__":
    main()
