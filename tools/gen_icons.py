#!/usr/bin/env python3
"""Generate the DeepKit 16x16 icon set.

Every icon is drawn once on a 16x16 monochrome canvas with the same 1 px
stroke, then emitted as a bitmap in src/core/deepkit_icons.h. The same canvas
is rendered to screenshots/deepkit_icons.png for visual review.

Run:  /usr/local/bin/python3 tools/gen_icons.py
"""
import math
import os

# Pillow is imported lazily in main(): the icon data itself is pure Python, so
# tests can import gen_icons and compare icons without extra packages.

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_H = os.path.join(ROOT, "src", "core", "deepkit_icons_data.h")
OUT_CPP = os.path.join(ROOT, "src", "core", "deepkit_icons_data.cpp")
OUT_PNG = os.path.join(ROOT, "screenshots", "deepkit_icons.png")
S = 16


class Canvas:
    def __init__(self):
        self.px = [[0] * S for _ in range(S)]

    def p(self, x, y):
        if 0 <= x < S and 0 <= y < S:
            self.px[y][x] = 1

    def clear(self, x, y):
        if 0 <= x < S and 0 <= y < S:
            self.px[y][x] = 0

    def line(self, x0, y0, x1, y1):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.p(x0, y0)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def rect(self, x0, y0, x1, y1, fill=False):
        if fill:
            for y in range(min(y0, y1), max(y0, y1) + 1):
                self.line(x0, y, x1, y)
        else:
            self.line(x0, y0, x1, y0)
            self.line(x1, y0, x1, y1)
            self.line(x1, y1, x0, y1)
            self.line(x0, y1, x0, y0)

    def circle(self, cx, cy, r, fill=False):
        if fill:
            for y in range(-r, r + 1):
                for x in range(-r, r + 1):
                    if x * x + y * y <= r * r:
                        self.p(cx + x, cy + y)
        else:
            steps = max(12, int(2 * math.pi * r * 2))
            last = None
            for i in range(steps + 1):
                a = 2 * math.pi * i / steps
                q = (int(round(cx + r * math.cos(a))), int(round(cy + r * math.sin(a))))
                if last:
                    self.line(last[0], last[1], q[0], q[1])
                last = q

    def arc(self, cx, cy, r, a0, a1):
        steps = max(8, int(abs(a1 - a0) * r / 2))
        last = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            q = (int(round(cx + r * math.cos(a))), int(round(cy + r * math.sin(a))))
            if last:
                self.line(last[0], last[1], q[0], q[1])
            last = q

    def tri(self, x0, y0, x1, y1, x2, y2, fill=False):
        if fill:
            xs = [x0, x1, x2]
            ys = [y0, y1, y2]
            for y in range(min(ys), max(ys) + 1):
                xl, xr = 99, -1
                for (ax, ay), (bx, by) in (((x0, y0), (x1, y1)), ((x1, y1), (x2, y2)), ((x2, y2), (x0, y0))):
                    if ay == by:
                        continue
                    if min(ay, by) <= y <= max(ay, by):
                        xx = ax + (bx - ax) * (y - ay) / (by - ay)
                        xl, xr = min(xl, xx), max(xr, xx)
                if xr >= xl:
                    self.line(int(round(xl)), y, int(round(xr)), y)
        else:
            self.line(x0, y0, x1, y1)
            self.line(x1, y1, x2, y2)
            self.line(x2, y2, x0, y0)

    def poly(self, pts):
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            self.line(a[0], a[1], b[0], b[1])

    def rows(self):
        out = []
        for y in range(S):
            v = 0
            for x in range(S):
                if self.px[y][x]:
                    v |= 1 << (15 - x)
            out.append(v)
        return out


def make(name):
    c = Canvas()
    n = name
    if n == "wifi":
        c.circle(8, 12, 1, True)
        c.arc(8, 12, 4, 225, 315)
        c.arc(8, 12, 7, 225, 315)
        c.arc(8, 12, 10, 228, 312)
    elif n == "bluetooth":
        c.line(8, 2, 8, 13)
        c.poly([(8, 2), (12, 5), (4, 10), (8, 13), (12, 8), (4, 5)])
    elif n == "rf":
        c.line(8, 4, 8, 13)
        c.line(4, 13, 12, 13)
        c.arc(8, 5, 3, 200, 340)
        c.arc(8, 5, 6, 205, 335)
        c.p(8, 3)
    elif n == "nrf24":
        c.rect(4, 7, 11, 12)
        for x in (5, 7, 9, 11):
            c.p(x, 5)
            c.p(x, 6)
        c.line(8, 2, 8, 4)
        c.p(7, 2)
        c.p(9, 2)
    elif n == "lora":
        c.line(8, 2, 8, 13)
        c.line(5, 13, 11, 13)
        c.line(8, 2, 5, 6)
        c.line(8, 2, 11, 6)
        c.arc(8, 5, 4, 210, 330)
        c.arc(8, 5, 7, 215, 325)
    elif n == "fm":
        c.rect(2, 5, 13, 12)
        c.circle(5, 8, 2)
        c.line(9, 7, 12, 7)
        c.line(9, 9, 12, 9)
        c.line(10, 5, 13, 1)
        c.p(6, 11)
        c.p(9, 11)
    elif n == "ethernet":
        c.rect(4, 3, 11, 9)
        for x in (5, 7, 9, 10):
            c.line(x, 9, x, 12)
        c.line(3, 3, 12, 3)
    elif n == "ir":
        c.rect(4, 2, 9, 13)
        c.rect(5, 4, 8, 6, True)
        c.p(6, 8)
        c.p(7, 8)
        c.p(6, 10)
        c.p(7, 10)
        c.line(11, 4, 14, 4)
        c.line(12, 6, 15, 6)
        c.line(11, 8, 14, 8)
    elif n == "tv":
        c.rect(1, 3, 14, 11)
        c.line(8, 11, 8, 14)
        c.line(5, 14, 11, 14)
        c.line(4, 6, 7, 6)
        c.line(4, 8, 9, 8)
    elif n == "projector":
        c.rect(2, 5, 11, 11)
        c.circle(8, 8, 2)
        c.line(12, 6, 15, 4)
        c.line(12, 8, 15, 8)
        c.line(12, 10, 15, 12)
        c.line(3, 12, 3, 14)
        c.line(10, 12, 10, 14)
    elif n == "folder":
        c.poly([(1, 4), (6, 4), (8, 6), (14, 6), (14, 13), (1, 13)])
        c.line(1, 8, 14, 8)
    elif n == "file":
        c.poly([(3, 1), (10, 1), (13, 4), (13, 14), (3, 14)])
        c.line(10, 1, 10, 4)
        c.line(10, 4, 13, 4)
        c.line(5, 7, 11, 7)
        c.line(5, 9, 11, 9)
        c.line(5, 11, 9, 11)
    elif n == "sd":
        c.poly([(4, 2), (11, 2), (13, 4), (13, 14), (4, 14)])
        c.rect(6, 2, 10, 4, True)
        for x in (6, 8, 10):
            c.line(x, 6, x, 8)
        c.line(6, 11, 11, 11)
    elif n == "script":
        c.line(5, 3, 2, 8)
        c.line(2, 8, 5, 13)
        c.line(11, 3, 14, 8)
        c.line(14, 8, 11, 13)
        c.line(9, 2, 7, 14)
    elif n == "terminal":
        c.rect(1, 2, 14, 13)
        c.line(1, 5, 14, 5)
        c.p(3, 4)
        c.p(5, 4)
        c.line(4, 8, 6, 9)
        c.line(4, 10, 6, 9)
        c.line(8, 10, 12, 10)
    elif n == "tools":
        c.line(3, 13, 9, 7)
        c.circle(11, 5, 3)
        c.line(9, 7, 11, 9)
        c.line(4, 12, 6, 14)
    elif n == "clock":
        c.circle(8, 8, 6)
        c.line(8, 8, 8, 4)
        c.line(8, 8, 11, 9)
    elif n == "gps":
        c.arc(8, 7, 4, 0, 360)
        c.poly([(4, 8), (8, 14), (12, 8)])
        c.circle(8, 7, 1, True)
    elif n == "rfid":
        c.rect(2, 5, 10, 11)
        c.line(4, 7, 8, 7)
        c.line(4, 9, 7, 9)
        c.arc(12, 8, 2, 300, 60)
        c.arc(12, 8, 4, 300, 60)
    elif n == "nfc":
        c.rect(4, 1, 11, 14)
        c.line(5, 12, 10, 12)
        c.arc(13, 6, 2, 300, 60)
        c.arc(13, 6, 4, 300, 60)
    elif n == "system":
        c.circle(8, 8, 5)
        c.circle(8, 8, 2)
        for a in range(0, 360, 45):
            r = math.radians(a)
            c.line(8 + 6 * math.cos(r), 8 + 6 * math.sin(r), 8 + 7.5 * math.cos(r), 8 + 7.5 * math.sin(r))
    elif n == "power":
        c.arc(8, 8, 5, 120, 420)
        c.line(8, 2, 8, 8)
    elif n == "battery":
        c.rect(1, 4, 12, 11)
        c.rect(13, 6, 14, 9, True)
        c.line(3, 6, 3, 9)
        c.line(5, 6, 5, 9)
        c.line(7, 6, 7, 9)
    elif n == "brightness":
        c.circle(8, 8, 3)
        for a in range(0, 360, 45):
            r = math.radians(a)
            c.line(8 + 5 * math.cos(r), 8 + 5 * math.sin(r), 8 + 7 * math.cos(r), 8 + 7 * math.sin(r))
    elif n == "sleep":
        c.arc(9, 7, 6, 40, 320)
        c.arc(9, 7, 4, 40, 320)
        c.line(4, 3, 4, 3)
        c.p(4, 3)
        c.p(12, 3)
        c.p(13, 4)
    elif n == "info":
        c.circle(8, 8, 6)
        c.line(8, 7, 8, 11)
        c.p(8, 4)
    elif n == "back":
        c.line(13, 8, 3, 8)
        c.line(3, 8, 7, 4)
        c.line(3, 8, 7, 12)
    elif n == "up":
        c.line(8, 13, 8, 3)
        c.line(8, 3, 4, 7)
        c.line(8, 3, 12, 7)
    elif n == "down":
        c.line(8, 3, 8, 13)
        c.line(8, 13, 4, 9)
        c.line(8, 13, 12, 9)
    elif n == "left":
        c.line(13, 8, 3, 8)
        c.line(3, 8, 7, 4)
        c.line(3, 8, 7, 12)
    elif n == "right":
        c.line(3, 8, 13, 8)
        c.line(13, 8, 9, 4)
        c.line(13, 8, 9, 12)
    elif n == "ok":
        c.line(2, 8, 6, 12)
        c.line(6, 12, 14, 3)
    elif n == "menu":
        c.line(2, 4, 13, 4)
        c.line(2, 8, 13, 8)
        c.line(2, 12, 13, 12)
    elif n == "cat":
        c.tri(2, 6, 4, 1, 7, 5, True)
        c.tri(14, 6, 12, 1, 9, 5, True)
        c.circle(8, 9, 5, False)
        c.p(6, 8); c.p(10, 8)
        c.p(8, 10)
        c.line(7, 11, 9, 11)
        c.line(1, 8, 4, 9)
        c.line(1, 10, 4, 10)
        c.line(12, 9, 15, 8)
        c.line(12, 10, 15, 10)
    elif n == "web":
        c.circle(8, 8, 6)
        c.line(2, 8, 14, 8)
        c.arc(8, 8, 3, 0, 360)
        c.line(8, 2, 8, 14)
    elif n == "keyboard":
        c.rect(1, 4, 14, 12)
        for x in (3, 5, 7, 9, 11):
            c.p(x, 6)
            c.p(x, 8)
        c.line(4, 10, 11, 10)
    elif n == "speaker":
        c.rect(2, 6, 5, 10, True)
        c.poly([(5, 6), (10, 2), (10, 14), (5, 10)])
        c.arc(11, 8, 2, 300, 60)
        c.arc(11, 8, 4, 300, 60)
    elif n == "mic":
        c.rect(6, 1, 10, 8, False)
        c.arc(8, 8, 4, 0, 180)
        c.line(8, 12, 8, 14)
        c.line(5, 14, 11, 14)
    elif n == "chip":
        c.rect(4, 4, 12, 12)
        c.rect(6, 6, 10, 10)
        for v in (5, 8, 11):
            c.line(v, 1, v, 4)
            c.line(v, 12, v, 15)
            c.line(1, v, 4, v)
            c.line(12, v, 15, v)
    elif n == "shield":
        c.poly([(8, 1), (13, 3), (13, 8), (8, 14), (3, 8), (3, 3)])
        c.line(5, 8, 7, 10)
        c.line(7, 10, 11, 5)
    elif n == "search":
        c.circle(7, 7, 4)
        c.line(10, 10, 14, 14)
    elif n == "download":
        c.line(8, 1, 8, 10)
        c.line(8, 10, 4, 6)
        c.line(8, 10, 12, 6)
        c.line(2, 12, 2, 14)
        c.line(2, 14, 14, 14)
        c.line(14, 12, 14, 14)
    elif n == "upload":
        c.line(8, 13, 8, 4)
        c.line(8, 4, 4, 8)
        c.line(8, 4, 12, 8)
        c.line(2, 12, 2, 14)
        c.line(2, 14, 14, 14)
        c.line(14, 12, 14, 14)
    elif n == "flash":
        c.poly([(9, 1), (3, 9), (7, 9), (5, 15), (13, 6), (9, 6), (12, 1)])
    elif n == "warning":
        c.poly([(8, 1), (15, 14), (1, 14)])
        c.line(8, 5, 8, 10)
        c.p(8, 12)
    elif n == "check":
        c.circle(8, 8, 6)
        c.line(4, 8, 7, 11)
        c.line(7, 11, 12, 5)
    elif n == "heart":
        c.arc(5, 6, 3, 150, 390)
        c.arc(11, 6, 3, 150, 390)
        c.poly([(2, 7), (8, 14), (14, 7)])
    elif n == "star":
        pts = []
        for i in range(10):
            a = math.radians(-90 + i * 36)
            r = 7 if i % 2 == 0 else 3
            pts.append((8 + r * math.cos(a), 8 + r * math.sin(a)))
        c.poly(pts)
    elif n == "link":
        c.arc(5, 8, 3, 90, 270)
        c.arc(11, 8, 3, 270, 90)
        c.line(5, 8, 11, 8)
    elif n == "wifi_ap":
        c.circle(8, 13, 1, True)
        c.arc(8, 13, 4, 225, 315)
        c.arc(8, 13, 7, 225, 315)
        c.line(11, 2, 15, 2)
        c.line(13, 1, 13, 5)
    elif n == "usb":
        c.line(8, 1, 8, 11)
        c.poly([(8, 1), (5, 4), (5, 2)])
        c.poly([(8, 1), (11, 4), (11, 2)])
        c.rect(6, 11, 10, 14)
        c.line(8, 8, 5, 8)
        c.p(5, 7)
        c.p(5, 9)
    elif n == "ble_connect":
        c.line(7, 2, 7, 13)
        c.poly([(7, 2), (11, 5), (3, 10), (7, 13), (11, 8), (3, 5)])
        c.arc(13, 4, 2, 300, 60)
    elif n == "wifi_down":
        c.circle(6, 13, 1, True)
        c.arc(6, 13, 4, 225, 315)
        c.arc(6, 13, 7, 225, 315)
        c.line(13, 2, 13, 8)
        c.line(13, 8, 10, 5)
        c.line(13, 8, 16, 5)
    elif n == "bt_down":
        c.line(6, 2, 6, 11)
        c.poly([(6, 2), (10, 5), (2, 10), (6, 11), (10, 8), (2, 5)])
        c.line(13, 2, 13, 8)
        c.line(13, 8, 10, 5)
        c.line(13, 8, 16, 5)
    elif n == "grid":
        for y in (1, 9):
            for x in (1, 9):
                c.rect(x, y, x + 5, y + 5)
    elif n == "dot":
        c.circle(8, 8, 3, True)
    else:
        raise SystemExit("unknown icon " + n)
    return c.rows()


ICONS = [
    "wifi", "bluetooth", "rf", "nrf24", "lora", "fm", "ethernet", "ir", "tv",
    "projector", "folder", "file", "sd", "script", "terminal", "tools", "clock",
    "gps", "rfid", "nfc", "system", "power", "battery", "brightness", "sleep",
    "info", "back", "up", "down", "left", "right", "ok", "menu", "cat", "web",
    "keyboard", "speaker", "mic", "chip", "shield", "search", "download",
    "upload", "flash", "warning", "check", "heart", "star", "link", "wifi_ap",
    "usb", "ble_connect", "wifi_down", "bt_down", "grid", "dot",
]


def main():
    from PIL import Image, ImageDraw

    os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)
    data = {n: make(n) for n in ICONS}
    with open(OUT_H, "w", encoding="utf-8") as f:
        f.write("// Generated by tools/gen_icons.py. Do not edit by hand.\n")
        f.write("#ifndef __DEEPKIT_ICONS_H__\n#define __DEEPKIT_ICONS_H__\n\n")
        f.write("#include <stdint.h>\n\n")
        f.write("enum DKIconId : uint8_t {\n")
        for i, n in enumerate(ICONS):
            f.write("    DK_ICON_%s = %d,\n" % (n.upper(), i))
        f.write("    DK_ICON_COUNT = %d\n};\n\n" % len(ICONS))
        f.write("struct DKIconDef { uint16_t row[16]; };\n\n")
        f.write("extern const DKIconDef DK_ICONS[DK_ICON_COUNT];\n\n")
        f.write("#endif // __DEEPKIT_ICONS_H__\n")
    with open(OUT_CPP, "w", encoding="utf-8") as f:
        f.write("// Generated by tools/gen_icons.py. Do not edit by hand.\n")
        f.write('#include "deepkit_icons_data.h"\n\n')
        f.write("const DKIconDef DK_ICONS[DK_ICON_COUNT] = {\n")
        for n in ICONS:
            rows = data[n]
            f.write("    { // %s\n        " % n)
            f.write(", ".join("0x%04X" % r for r in rows))
            f.write("\n    },\n")
        f.write("};\n")

    # Contact sheet: 8 columns, 16 px icons scaled 4x with labels.
    cols = 8
    cell = 96
    rows = (len(ICONS) + cols - 1) // cols
    img = Image.new("RGB", (cols * cell, rows * cell), (16, 12, 24))
    d = ImageDraw.Draw(img)
    try:
        from PIL import ImageFont
        fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 13)
    except Exception:
        fnt = None
    for i, n in enumerate(ICONS):
        cx = (i % cols) * cell
        cy = (i // cols) * cell
        for y in range(16):
            for x in range(16):
                if data[n][y] & (1 << (15 - x)):
                    d.rectangle([cx + 20 + x * 4, cy + 10 + y * 4, cx + 23 + x * 4, cy + 13 + y * 4], fill=(230, 149, 255))
        d.text((cx + 20, cy + 78), n, fill=(235, 225, 250), font=fnt)
    img.save(OUT_PNG)
    print("wrote", OUT_H, "and", OUT_PNG)


if __name__ == "__main__":
    main()
