#!/usr/bin/env python3
"""
DeepKit firmware simulator / screenshot renderer.

This does NOT re-draw the mascot with a different code path: it parses the
generated C arrays in firmware/MomentumS3/gen_cat.cpp, gen_logo.cpp and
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
BG = (7, 16, 31)
PANEL = (12, 26, 48)
FG = (92, 200, 255)
DIM = (52, 84, 120)
WHITE = (235, 246, 255)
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


def parse_logo():
    text = read(os.path.join(FW, "gen_logo.cpp"))
    arr = parse_byte_arrays(text)
    m = re.search(r"const LogoFrame LOGO_FRAMES\[\] = \{(.*?)\};", text, re.S)
    return arr, [(n, int(sz)) for n, sz in re.findall(r"\{(LOGO_\w+),(\d+)\}", m.group(1))]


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
    # paw
    d.ellipse([4, 6, 8, 10], fill=FG)
    for cx, cy in [(2, 4), (4, 2), (7, 2), (9, 4)]:
        d.ellipse([cx, cy, cx + 2, cy + 2], fill=FG)
    text(d, (14, 7), "DEEPKIT", ImageFont.truetype(FONT_B, 9), FG, anchor="lm")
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


def home(cat_img, bubble=None, clock="20:24", batt=82):
    im = Image.new("RGB", (W, H), BG)
    im.paste(cat_img, (4, 14), cat_img)
    if bubble:
        draw_bubble(im, bubble)
    d = ImageDraw.Draw(im)
    draw_status_bar(d, clock, batt)
    return im


# ---------------------------------------------------------------- 1-bit screens
def menu_canvas(selected=0, style=0):
    """Render the 128x64 Flipper-style menu, then upscale to 240x128."""
    c = Image.new("L", (128, 64), 0)
    d = ImageDraw.Draw(c)
    f1 = ImageFont.truetype(FONT_B, 9)
    f2 = ImageFont.truetype(FONT, 8)
    items = ["Infrared", "Bad KB", "Wireless", "Apps", "DeepKit", "Settings"]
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
    # paw
    d.ellipse([8, 10, 16, 18], fill=255)
    for cx, cy in [(5, 7), (8, 4), (12, 4), (15, 7)]:
        d.ellipse([cx, cy, cx + 3, cy + 3], fill=255)
    d.text((24, 14), "Nyx", font=f1, fill=255, anchor="lm")
    d.text((24, 25), "Mood: Curious", font=f2, fill=255, anchor="lm")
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
    global ICONS
    cat_arr, pal, cat_frames, anims = parse_cat()
    logo_arr, logo_frames = parse_logo()
    ICONS = parse_icons()
    print("parsed: %d cat arrays, %d anims, %d icons, %d logo frames" %
          (len(cat_arr), len(anims), len(ICONS), len(logo_frames)))

    def frame(anim_name, idx):
        a = next(x for x in anims if x["name"] == anim_name)
        entries = cat_frames[a["key"]]
        name, size = entries[idx % len(entries)]
        data = cat_arr[name]
        if len(data) != size:
            raise SystemExit("size mismatch %s: %d != %d" % (name, len(data), size))
        px = decode_rle(data, 232, 118)
        return sprite_rgba(px, 232, 118, pal)

    # mascot screens
    home(frame("Idle", 0), "Mrrrow.").save(os.path.join(OUT, "screen_home_idle.png"))
    home(frame("Idle", 3), "Nyaa?").save(os.path.join(OUT, "screen_home_blink.png"))
    home(frame("Hiss", 2), "*HISS*").save(os.path.join(OUT, "screen_home_hiss.png"))
    home(frame("Bite", 5), "CHOMP!").save(os.path.join(OUT, "screen_home_bite.png"))
    home(frame("Play", 3), "Ball!").save(os.path.join(OUT, "screen_home_play.png"))
    home(frame("Chase", 5), "Squeak!").save(os.path.join(OUT, "screen_home_chase.png"))
    home(frame("Sleep", 1), "Zzz...").save(os.path.join(OUT, "screen_home_sleep.png"))
    home(frame("Happy", 2), "Purrr...").save(os.path.join(OUT, "screen_home_happy.png"))

    # menus / apps
    menu_canvas(2, 0).save(os.path.join(OUT, "screen_menu_dsi.png"))
    menu_canvas(2, 1).save(os.path.join(OUT, "screen_menu_list.png"))
    list_screen("Settings", ["Display & Sound", "Power", "Passport", "Storage"], 1).save(
        os.path.join(OUT, "screen_settings.png"))
    list_screen("Power", [("Auto Sleep", "30s"), ("Cat Play", "OFF"), ("Sleep Now", "")], 0).save(
        os.path.join(OUT, "screen_power.png"))
    list_screen("Display", [("Brightness", "60%"), ("Screen Timeout", "30s"), ("Sound", "ON")], 0).save(
        os.path.join(OUT, "screen_display.png"))
    portal_screen().save(os.path.join(OUT, "screen_portal.png"))
    passport_screen().save(os.path.join(OUT, "screen_passport.png"))

    # boot logo (real logo frame)
    name, size = logo_frames[1]
    data = logo_arr[name]
    px = decode_rle(data, 240, 135)
    logo = sprite_rgba(px, 240, 135, pal).convert("RGB")
    boot_screen(logo).save(os.path.join(OUT, "screen_boot.png"))
    logo.save(os.path.join(OUT, "screen_logo.png"))

    print("wrote screens to", OUT)


if __name__ == "__main__":
    main()
