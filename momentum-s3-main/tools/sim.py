#!/usr/bin/env python3
"""
DeepKit firmware simulator / screenshot renderer.

This does NOT re-draw the mascot with a different code path: it parses the
generated C arrays in firmware/MomentumS3/gen_cat.cpp and
gen_icons.h, decodes the real 4-bit RLE / XBM data, and composites the
screens the firmware draws.  If a frame or icon is broken, the screenshots
break too - so this doubles as an asset integrity test.

Outputs screenshots/*.png
"""
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FW = os.path.join(ROOT, "firmware", "MomentumS3")
OUT = os.path.join(ROOT, "screenshots")
os.makedirs(OUT, exist_ok=True)

W, H = 240, 135
CAT_W, CAT_H = 174, 88
BG = (10, 6, 24)
PANEL = (24, 16, 52)
FG = (155, 123, 255)
DIM = (96, 78, 150)
WHITE = (240, 238, 255)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def read(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def parse_byte_arrays(text):
    out = {}
    for m in re.finditer(r"static const uint8_t (\w+)\[\] PROGMEM = \{(.*?)\};", text, re.S):
        body = m.group(2)
        out[m.group(1)] = bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{1,2})", body))
    return out


def parse_palette(text):
    m = re.search(r"CAT_PAL565\[16\] = \{(.*?)\};", text, re.S)
    vals = [int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{4})", m.group(1))]
    pal = []
    for v in vals:
        r = ((v >> 11) & 0x1F) * 255 // 31
        g = ((v >> 5) & 0x3F) * 255 // 63
        b = (v & 0x1F) * 255 // 31
        pal.append((r, g, b))
    return pal


def parse_cat_dims():
    text = read(os.path.join(FW, "gen_cat.h"))
    w = int(re.search(r"#define CAT_W (\d+)", text).group(1))
    h = int(re.search(r"#define CAT_H (\d+)", text).group(1))
    return w, h


def parse_cat():
    text = read(os.path.join(FW, "gen_cat.cpp"))
    arr = parse_byte_arrays(text)
    pal = parse_palette(read(os.path.join(FW, "gen_cat.h")))
    frames = {}
    for m in re.finditer(r"static const CatFrame (CAT_\w+)_frames\[\] = \{(.*?)\};", text, re.S):
        key = m.group(1)
        frames[key] = [(n, int(sz)) for n, sz in re.findall(r"\{(CAT_\w+),(\d+)\}", m.group(2))]
    anims = []
    am = re.search(r"const CatAnim CAT_ANIMS\[\] = \{(.*?)\};", text, re.S)
    for line in am.group(1).strip().splitlines():
        mm = re.match(r'\{"(\w+)",(CAT_\w+)_frames,(\d+),(\d+)\}', line.strip().rstrip(","))
        if mm:
            anims.append({"name": mm.group(1), "key": mm.group(2), "count": int(mm.group(3)), "fps": int(mm.group(4))})
    return arr, pal, frames, anims


def parse_boot():
    text = read(os.path.join(FW, "gen_boot.cpp"))
    arr = parse_byte_arrays(text)
    pm = re.search(r"BOOT_PAL565\[16\] = \{(.*?)\};", text, re.S)
    pal = []
    for v in re.findall(r"0x([0-9a-fA-F]{4})", pm.group(1)):
        v = int(v, 16)
        r = ((v >> 11) & 0x1F) * 255 // 31
        g = ((v >> 5) & 0x3F) * 255 // 63
        b = (v & 0x1F) * 255 // 31
        pal.append((r, g, b))
    m = re.search(r"const BootFrame BOOT_FRAMES\[\] = \{(.*?)\};", text, re.S)
    return arr, pal, [(n, int(sz)) for n, sz in re.findall(r"\{(BOOT_\w+),(\d+)\}", m.group(1))]


def parse_icons():
    text = read(os.path.join(FW, "gen_icons.h"))
    arr = parse_byte_arrays(text)
    icons = {}
    for m in re.finditer(r"static const Icon (\w+) = \{(\d+),(\d+),(\d+),(\d+),(\w+)\};", text):
        name, w, h, nf, fps, fvar = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)), m.group(6)
        first = None
        if nf > 1:
            pm = re.search(r"static const uint8_t\* const " + re.escape(fvar) + r"\[\] = \{(.*?)\};", text, re.S)
            if pm:
                first = pm.group(1).split(",")[0].strip()
        else:
            pm = re.search(r"static const uint8_t\* const " + re.escape(fvar) + r"\[\] = \{(.*?)\};", text, re.S)
            if pm:
                first = pm.group(1).split(",")[0].strip()
        if first in arr:
            icons[name] = {"w": w, "h": h, "data": arr[first], "frames": nf}
    return icons


def decode_rle(data, w, h):
    px = []
    i = 0
    while i + 1 < len(data) and len(px) < w * h:
        cnt, idx = data[i], data[i + 1]
        px.extend([idx & 0xF] * cnt)
        i += 2
    if len(px) < w * h:
        px.extend([0] * (w * h - len(px)))
    return px[:w * h]


def sprite_rgba(px, w, h, pal):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    p = im.load()
    for y in range(h):
        for x in range(w):
            idx = px[y * w + x]
            if idx:
                p[x, y] = pal[idx] + (255,)
    return im


def xbm_ink(data, w, h):
    bpr = (w + 7) // 8
    pts = []
    for y in range(h):
        for x in range(w):
            if data[y * bpr + x // 8] & (1 << (x & 7)):
                pts.append((x, y))
    return pts


# ---------------------------------------------------------------- chrome
def text(d, xy, s, font, fill=WHITE, anchor=None):
    d.text(xy, s, font=font, fill=fill, anchor=anchor)


def draw_status_bar(d, clock="20:24", batt=82):
    d.rectangle([0, 0, W, 13], fill=BG)
    d.line([0, 13, W, 13], fill=DIM)
    text(d, (6, 7), "NYX", ImageFont.truetype(FONT_B, 9), FG, anchor="lm")
    text(d, (120, 7), clock, ImageFont.truetype(FONT, 9), WHITE, anchor="mm")
    # battery
    x, y = 212, 2
    d.rectangle([x, y, x + 22, y + 10], outline=DIM)
    d.rectangle([x + 22, y + 3, x + 24, y + 7], fill=DIM)
    d.rectangle([x + 2, y + 2, x + 2 + int(18 * batt / 100), y + 8], fill=FG)
    text(d, (x - 3, y + 5), str(batt), ImageFont.truetype(FONT, 8), FG, anchor="rm")


def draw_bubble(im, s, x=148, y=17, w=86):
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT_B, 9)
    lines = s.split("\n")
    h = len(lines) * 11 + 8
    d.rounded_rectangle([x, y, x + w, y + h], radius=5, fill=PANEL, outline=FG)
    for i, ln in enumerate(lines):
        text(d, (x + 6, y + 6 + i * 11), ln, f, WHITE)


def draw_home_box(im, front=False):
    d = ImageDraw.Draw(im)
    x, y, w, h = 168, 94, 66, 38
    if not front:
        d.rectangle([x + 3, y + 8, x + w - 3, y + h], fill=(92, 56, 30))
        d.polygon([(x + 2, y + 9), (x + 20, y - 2), (x + 25, y + 10)], fill=(150, 96, 52))
        d.polygon([(x + w - 2, y + 9), (x + w - 20, y - 2), (x + w - 25, y + 10)], fill=(150, 96, 52))
        d.rectangle([x + 5, y + 7, x + w - 5, y + 9], fill=(196, 146, 92))
    else:
        d.rectangle([x, y + 18, x + w, y + h], fill=(150, 96, 52))
        d.rectangle([x, y + 18, x + w, y + h], outline=(92, 56, 30))
        d.rectangle([x + w // 2 - 2, y + 18, x + w // 2 + 2, y + h], fill=(214, 202, 174))
        d.rectangle([x + 4, y + h + 1, x + w - 4, y + h + 3], fill=PANEL)


def home(cat_img, cat_x=20):
    im = Image.new("RGB", (W, H), BG)
    draw_home_box(im, False)
    im.paste(cat_img, (cat_x, 135 - CAT_H - 4), cat_img)
    draw_home_box(im, True)
    d = ImageDraw.Draw(im)
    draw_status_bar(d, "20:24", 82)
    return im


# ---------------------------------------------------------------- 1-bit screens
def menu_canvas(selected=0, style=0):
    """Render the 128x64 Flipper-style menu, then upscale to 240x128."""
    c = Image.new("L", (128, 64), 0)
    d = ImageDraw.Draw(c)
    f1 = ImageFont.truetype(FONT_B, 9)
    f2 = ImageFont.truetype(FONT, 8)
    items = ["Commands", "Infrared", "Bad KB", "Wireless", "Bruce", "Apps", "Tools", "Nyx", "Settings"]
    icons = ["A_Infrared_14", "A_BadUsb_14", "A_Sub1ghz_14", "A_Plugins_14", "A_Momentum_14", "A_Settings_14"]
    n = len(items)
    if style == 0:
        # top bar
        d.rounded_rectangle([0, 0, 127, 17], radius=3, outline=255)
        d.rectangle([103, 4, 124, 12], outline=255)
        d.rectangle([105, 6, 105 + int(17 * 0.82), 10], fill=255)
        # carousel
        for i in range(-2, 3):
            sp = (selected + n * 2 + i) % n
            w, h, px, py = 24, 26, 64, 40
            if i == 0:
                w += 6; h += 4
                d.rounded_rectangle([px - w // 2, py - h // 2, px + w // 2, py + h // 2 + 5], radius=3, outline=255)
                d.text((px, py - h // 2 - 6), items[sp], font=f1, fill=255, anchor="mb")
            else:
                px += (w + 6) * i
                py += 2
                d.rounded_rectangle([px - w // 2, py - h // 2, px + w // 2, py + h // 2], radius=1, outline=255)
            ic = ICONS.get(icons[sp])
            if ic:
                ink = xbm_ink(ic["data"], ic["w"], ic["h"])
                for (ix, iy) in ink:
                    d.point((px - 7 + ix, py - 7 + iy), fill=255)
        # scrollbar
        d.rectangle([0, 61, 127, 63], fill=255)
        for xx in range(0, 128, 2):
            d.point((xx, 62), fill=0)
        bw = 128 / n
        d.rectangle([int(bw * selected), 61, int(bw * selected + bw), 63], fill=255)
    else:
        for i in range(3):
            sp = (selected + n + i - 1) % n
            y = 3 + 22 * i
            ic = ICONS.get(icons[sp])
            if ic:
                for (ix, iy) in xbm_ink(ic["data"], ic["w"], ic["h"]):
                    d.point((4 + ix, y + iy), fill=255)
            d.text((22, y + 8), items[sp], font=(f1 if i == 1 else f2), fill=255, anchor="lm")
        d.rectangle([0, 21, 123, 42], outline=255)
        # scrollbar
        d.rectangle([125, 0, 127, 63], fill=255)
        for yy in range(0, 64, 2):
            d.point((126, yy), fill=0)
        bh = 64 / n
        d.rectangle([125, int(bh * selected), 127, int(bh * selected + bh)], fill=255)
    # scale 128x64 -> 240x128
    c = c.resize((240, 128), Image.NEAREST)
    out = Image.new("RGB", (W, H), BG)
    mask = Image.new("L", (W, H), 0)
    mask.paste(c, (0, 3))
    out.paste(Image.new("RGB", (W, H), FG), (0, 0), mask)
    return out


def list_screen(title, rows, selected=0, header=True):
    c = Image.new("L", (128, 64), 0)
    d = ImageDraw.Draw(c)
    f1 = ImageFont.truetype(FONT_B, 9)
    f2 = ImageFont.truetype(FONT, 8)
    y0 = 0
    if header:
        d.text((4, 10), title, font=f1, fill=255, anchor="lm")
        d.rectangle([103, 2, 124, 10], outline=255)
        d.rectangle([105, 4, 105 + int(17 * 0.82), 8], fill=255)
        y0 = 16
    for i, row in enumerate(rows[:4]):
        label, value = row if isinstance(row, (tuple, list)) else (row, "")
        y = y0 + i * 16
        sel = i == selected
        if sel:
            d.rounded_rectangle([0, y, 123, y + 15], radius=2, fill=255)
            d.text((6, y + 12), label, font=f2, fill=0, anchor="lm")
            if value:
                d.text((118, y + 12), value, font=f2, fill=0, anchor="rm")
        else:
            d.text((6, y + 12), label, font=f2, fill=255, anchor="lm")
            if value:
                d.text((118, y + 12), value, font=f2, fill=255, anchor="rm")
    d.rectangle([125, y0, 127, 63], fill=255)
    for yy in range(y0, 64, 2):
        d.point((126, yy), fill=0)
    bh = (64 - y0) / max(1, len(rows))
    d.rectangle([125, int(y0 + bh * selected), 127, int(y0 + bh * selected + bh)], fill=255)
    c = c.resize((240, 128), Image.NEAREST)
    out = Image.new("RGB", (W, H), BG)
    mask = Image.new("L", (W, H), 0)
    mask.paste(c, (0, 3))
    out.paste(Image.new("RGB", (W, H), FG), (0, 0), mask)
    return out



def canvas_screen(c):
    c = c.resize((240, 128), Image.NEAREST)
    out = Image.new("RGB", (W, H), BG)
    mask = Image.new("L", (W, H), 0)
    mask.paste(c, (0, 3))
    out.paste(Image.new("RGB", (W, H), FG), (0, 0), mask)
    return out


def ir_discovery_screen():
    c = Image.new("L", (128, 64), 0)
    d = ImageDraw.Draw(c)
    f1 = ImageFont.truetype(FONT_B, 9)
    f2 = ImageFont.truetype(FONT, 8)
    d.text((4, 10), "IR search", font=f1, fill=255, anchor="lm")
    d.text((4, 24), "TVs", font=f2, fill=255, anchor="lm")
    d.text((4, 35), "12/240  NEC", font=f2, fill=255, anchor="lm")
    d.text((4, 46), "OK = it reacted", font=f2, fill=255, anchor="lm")
    d.text((4, 57), "Back = stop", font=f2, fill=255, anchor="lm")
    d.rectangle([4, 62, 124, 62], outline=255)
    d.rectangle([4, 62, 64, 62], fill=255)
    return canvas_screen(c)


def ir_sniffer_screen():
    c = Image.new("L", (128, 64), 0)
    d = ImageDraw.Draw(c)
    f1 = ImageFont.truetype(FONT_B, 9)
    f2 = ImageFont.truetype(FONT, 8)
    d.text((4, 10), "IR sniffer", font=f1, fill=255, anchor="lm")
    d.text((4, 23), "NEC 32 bit", font=f2, fill=255, anchor="lm")
    d.text((4, 34), "A 04EB  C 10EF", font=f2, fill=255, anchor="lm")
    d.text((4, 45), "V 20DF10EF", font=f2, fill=255, anchor="lm")
    d.text((4, 56), "* TVs / Power", font=f2, fill=255, anchor="lm")
    return canvas_screen(c)


def nyx_stats_screen():
    c = Image.new("L", (128, 64), 0)
    d = ImageDraw.Draw(c)
    f1 = ImageFont.truetype(FONT_B, 9)
    f2 = ImageFont.truetype(FONT, 8)
    d.text((4, 10), "Nyx", font=f1, fill=255, anchor="lm")
    d.text((4, 21), "Lv 7  XP 1240  Bond 124", font=f2, fill=255, anchor="lm")
    for i, (lab, val) in enumerate([("Hunger", 0.72), ("Energy", 0.55), ("Mood", 0.86)]):
        y = 29 + i * 10
        d.text((4, y + 4), lab, font=f2, fill=255, anchor="lm")
        d.rectangle([50, y, 122, y + 6], outline=255)
        d.rectangle([52, y + 2, 52 + int(68 * val), y + 4], fill=255)
    d.text((4, 60), "OK pet  Down feed  Up rest", font=f2, fill=255, anchor="lm")
    return canvas_screen(c)


def make_preview(paths, out):
    cols = 3
    rows = (len(paths) + cols - 1) // cols
    pad, label = 8, 18
    cw, ch = 240, 135
    Wp = cols * cw + (cols + 1) * pad
    Hp = rows * (ch + label) + (rows + 1) * pad
    sheet = Image.new("RGB", (Wp, Hp), (8, 5, 18))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(FONT_B, 12)
    for i, (p, title) in enumerate(paths):
        x = pad + (i % cols) * (cw + pad)
        y = pad + (i // cols) * (ch + label + pad)
        im = Image.open(p).convert("RGB")
        sheet.paste(im, (x, y))
        d.text((x + 2, y + ch + 2), title, font=f, fill=(200, 185, 255))
    sheet.save(out)

def portal_screen():
    c = Image.new("L", (128, 64), 0)
    d = ImageDraw.Draw(c)
    f1 = ImageFont.truetype(FONT_B, 9)
    f2 = ImageFont.truetype(FONT, 8)
    d.text((2, 10), "Bad Portal", font=f1, fill=255, anchor="lm")
    d.rectangle([103, 2, 124, 10], outline=255)
    d.rectangle([105, 4, 105 + int(17 * 0.64), 8], fill=255)
    rows = ["AP: Free WiFi", "Clients: 3", "Captured: 2", "192.168.4.1"]
    for i, r in enumerate(rows):
        d.text((2, 22 + i * 10), r, font=f2, fill=255, anchor="lm")
    d.rectangle([44, 52, 84, 63], fill=255)
    d.text((64, 57), "Stop", font=f2, fill=0, anchor="mm")
    c = c.resize((240, 128), Image.NEAREST)
    out = Image.new("RGB", (W, H), BG)
    mask = Image.new("L", (W, H), 0)
    mask.paste(c, (0, 3))
    out.paste(Image.new("RGB", (W, H), FG), (0, 0), mask)
    return out


def passport_screen():
    c = Image.new("L", (128, 64), 0)
    d = ImageDraw.Draw(c)
    f1 = ImageFont.truetype(FONT_B, 10)
    f2 = ImageFont.truetype(FONT, 8)
    d.text((8, 14), "Nyx", font=f1, fill=255, anchor="lm")
    d.text((8, 25), "Mood: Curious", font=f2, fill=255, anchor="lm")
    d.text((4, 40), "Level 12   Bond 137", font=f2, fill=255, anchor="lm")
    d.rounded_rectangle([4, 46, 120, 55], radius=2, outline=255)
    d.rectangle([6, 48, 6 + int(112 * 0.63), 53], fill=255)
    d.text((4, 61), "63%", font=f2, fill=255, anchor="lm")
    d.text((40, 61), "OK/DOWN = back", font=f2, fill=255, anchor="lm")
    c = c.resize((240, 128), Image.NEAREST)
    out = Image.new("RGB", (W, H), BG)
    mask = Image.new("L", (W, H), 0)
    mask.paste(c, (0, 3))
    out.paste(Image.new("RGB", (W, H), FG), (0, 0), mask)
    return out


def boot_screen(logo_img):
    im = Image.new("RGB", (W, H), (0, 0, 0))
    im.paste(logo_img, (0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 131, 168, 134], fill=FG)
    return im


def main():
    global ICONS, CAT_W, CAT_H
    CAT_W, CAT_H = parse_cat_dims()
    cat_arr, pal, cat_frames, anims = parse_cat()
    boot_arr, boot_pal, boot_frames = parse_boot()
    ICONS = parse_icons()
    print("parsed: %d cat arrays, %d anims, %d icons, %d boot frames" %
          (len(cat_arr), len(anims), len(ICONS), len(boot_frames)))

    def frame(anim_name, idx):
        a = next(x for x in anims if x["name"] == anim_name)
        entries = cat_frames[a["key"]]
        name, size = entries[idx % len(entries)]
        data = cat_arr[name]
        if len(data) != size:
            raise SystemExit("size mismatch %s: %d != %d" % (name, len(data), size))
        px = decode_rle(data, CAT_W, CAT_H)
        return sprite_rgba(px, CAT_W, CAT_H, pal)

    # mascot screens
    home(frame("Idle", 0), 20).save(os.path.join(OUT, "screen_home_idle.png"))
    home(frame("Idle", 3), 20).save(os.path.join(OUT, "screen_home_blink.png"))
    home(frame("Hiss", 2), 20).save(os.path.join(OUT, "screen_home_hiss.png"))
    home(frame("Bite", 5), 20).save(os.path.join(OUT, "screen_home_bite.png"))
    home(frame("Play", 3), 20).save(os.path.join(OUT, "screen_home_play.png"))
    home(frame("Chase", 5), 20).save(os.path.join(OUT, "screen_home_chase.png"))
    home(frame("Sleep", 1), 70).save(os.path.join(OUT, "screen_home_sleep.png"))
    home(frame("Happy", 2), 20).save(os.path.join(OUT, "screen_home_happy.png"))
    home(frame("Walk", 4), 45).save(os.path.join(OUT, "screen_home_walk.png"))

    # menus / apps
    menu_canvas(2, 0).save(os.path.join(OUT, "screen_menu_dsi.png"))
    menu_canvas(2, 1).save(os.path.join(OUT, "screen_menu_list.png"))
    list_screen("Settings", ["Display & Sound", "Power", "Passport", "Storage"], 1).save(
        os.path.join(OUT, "screen_settings.png"))
    list_screen("Power", [("Eco Level", "Balanced"), ("Auto Sleep", "30s"), ("Cat Play", "OFF"), ("Sleep Now", "")], 0).save(
        os.path.join(OUT, "screen_power.png"))
    list_screen("Display", [("Brightness", "60%"), ("Screen Timeout", "30s"), ("Sound", "ON")], 0).save(
        os.path.join(OUT, "screen_display.png"))
    list_screen("Commands", ["Search...", "Quick", "Wireless", "Infrared", "Bad KB", "Apps", "Nyx", "Display", "Power", "System"], 0).save(
        os.path.join(OUT, "screen_commands.png"))
    list_screen("Results: ir", ["IR: search nearby", "IR sniffer", "Found devices", "Search commands"], 0).save(
        os.path.join(OUT, "screen_search.png"))
    list_screen("Tools", ["Stopwatch", "Timer", "Password", "Random", "Morse SOS", "Converter", "I2C scan", "Power"], 0).save(
        os.path.join(OUT, "screen_tools.png"))
    list_screen("Bruce", ["WiFi", "Bluetooth", "Infrared", "Wire Tools", "Others", "Clock", "File", "Config"], 0).save(
        os.path.join(OUT, "screen_bruce.png"))
    list_screen("WiFi", ["Connect to WiFi", "Start WiFi AP", "Turn Off WiFi", "AP info"], 0).save(
        os.path.join(OUT, "screen_bruce_wifi.png"))
    list_screen("WiFi Defense", ["Deauth Detect", "NetCut Detect", "ARP Hosts", "Rogue AP", "Jam/Noise", "WiFi Audit"], 0).save(
        os.path.join(OUT, "screen_wifi_defense.png"))
    list_screen("WiFi TCP", ["Client TCP", "Listen TCP", "TelNET"], 0).save(
        os.path.join(OUT, "screen_wifi_tcp.png"))
    ir_discovery_screen().save(os.path.join(OUT, "screen_ir_discovery.png"))
    ir_sniffer_screen().save(os.path.join(OUT, "screen_ir_sniffer.png"))
    list_screen("IR full DB", ["TV-B-Gone full DB", "Universal codes full DB", "Back"], 0).save(
        os.path.join(OUT, "screen_ir_full_db.png"))
    list_screen("BLE beacon", ["iBeacon", "BLE Scan", "BLE Spam"], 0).save(
        os.path.join(OUT, "screen_ble_ibeacon.png"))
    nyx_stats_screen().save(os.path.join(OUT, "screen_nyx_stats.png"))
    portal_screen().save(os.path.join(OUT, "screen_portal.png"))
    passport_screen().save(os.path.join(OUT, "screen_passport.png"))

    # boot animation (real generated frames)
    def boot_img(idx):
        name, size = boot_frames[idx]
        data = boot_arr[name]
        if len(data) != size:
            raise SystemExit("size mismatch %s: %d != %d" % (name, len(data), size))
        return sprite_rgba(decode_rle(data, 240, 135), 240, 135, boot_pal).convert("RGB")

    boot_img(0).save(os.path.join(OUT, "screen_boot_box.png"))
    boot_img(5).save(os.path.join(OUT, "screen_boot_jump.png"))
    boot_img(8).save(os.path.join(OUT, "screen_boot_stretch.png"))
    logo = boot_img(12)
    logo.save(os.path.join(OUT, "screen_boot.png"))

    make_preview([
        (os.path.join(OUT, "screen_boot_box.png"), "Boot: Nyx in a box"),
        (os.path.join(OUT, "screen_boot_jump.png"), "Boot: jump out"),
        (os.path.join(OUT, "screen_boot_stretch.png"), "Boot: stretch"),
        (os.path.join(OUT, "screen_boot.png"), "Nyx boot card"),
        (os.path.join(OUT, "screen_home_idle.png"), "Home: Nyx"),
        (os.path.join(OUT, "screen_home_hiss.png"), "Hiss"),
        (os.path.join(OUT, "screen_home_bite.png"), "Bite"),
        (os.path.join(OUT, "screen_home_walk.png"), "Walk + box home"),
        (os.path.join(OUT, "screen_commands.png"), "Command palette"),
        (os.path.join(OUT, "screen_ir_discovery.png"), "Smart IR search"),
        (os.path.join(OUT, "screen_ir_full_db.png"), "Full Bruce IR database"),
        (os.path.join(OUT, "screen_ble_ibeacon.png"), "BLE iBeacon"),
        (os.path.join(OUT, "screen_bruce.png"), "Bruce menu"),
        (os.path.join(OUT, "screen_bruce_wifi.png"), "Bruce WiFi tools"),
        (os.path.join(OUT, "screen_wifi_defense.png"), "Passive WiFi defense"),
        (os.path.join(OUT, "screen_wifi_tcp.png"), "WiFi TCP tools"),
        (os.path.join(OUT, "screen_nyx_stats.png"), "Nyx stats"),
    ], os.path.join(OUT, "deepkit_preview.png"))

    print("wrote screens to", OUT)


if __name__ == "__main__":
    main()
