#!/usr/bin/env python3
"""
DeepKit boot animation generator.

16 full-screen frames (240x135, 4-bit RLE) telling the boot story:
  cat in a box -> jumps out -> stretches -> "DeepKit / M5StickS3 firmware"
with a paw print, while a progress bar says "Preparing files...".

Writes:
  firmware/MomentumS3/gen_boot.cpp/.h
  screenshots/boot_*.png
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import gen_cat as gc

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_FW = os.path.join(ROOT, "firmware", "MomentumS3")
OUT_SHOTS = os.path.join(ROOT, "screenshots")
os.makedirs(OUT_SHOTS, exist_ok=True)

W, H = 240, 135
SS = 4
FONT_BOLD = gc.FONT_BOLD
FONT_MONO = gc.FONT_MONO

BG_TOP = (10, 6, 24)
BG_BOT = (24, 16, 52)
BOX = (30, 37, 55)
BOX_DARK = (13, 15, 22)
BOX_LIGHT = (62, 56, 105)
TAPE = (255, 158, 44)
PURPLE = (155, 123, 255)
BLUE = (92, 200, 255)
WHITE = (240, 238, 255)
GRAY = (152, 162, 184)


def P(x, y):
    return (x * SS, y * SS)


def sc(v):
    return int(round(v * SS))


def font(path, size):
    return ImageFont.truetype(path, size * SS)


F_TITLE = font(FONT_BOLD, 40)
F_SUB = font(FONT_MONO, 13)
F_SMALL = font(FONT_MONO, 9)
F_TINY = font(FONT_MONO, 7)


def background():
    img = Image.new("RGBA", (W * SS, H * SS), BG_TOP + (255,))
    d = ImageDraw.Draw(img)
    for y in range(H * SS):
        t = y / (H * SS - 1)
        r = int(BG_TOP[0] + (BG_BOT[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOT[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOT[2] - BG_TOP[2]) * t)
        d.line([(0, y), (W * SS, y)], fill=(r, g, b, 255))
    rnd = random.Random(7)
    for _ in range(90):
        x = rnd.randrange(W * SS)
        y = rnd.randrange(H * SS)
        a = rnd.randrange(25, 110)
        r = rnd.choice((PURPLE, BLUE, WHITE))
        d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=r + (a,))
    return img


def draw_box_back(img, open_amt):
    d = ImageDraw.Draw(img)
    bx0, bx1, by0, by1 = 46, 194, 96, 134
    # soft shadow under the box
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([P(bx0 - 8, by1 - 6), P(bx1 + 8, by1 + 6)], fill=(0, 0, 0, 120))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(sc(3))))

    # back flap
    d.polygon([P(bx0 + 6, by0), P(bx0 + 18, by0 - 26), P(120, by0 - 34),
               P(bx1 - 18, by0 - 26), P(bx1 - 6, by0)], fill=BOX_DARK + (255,))

    # open side flaps rotate outwards
    a = open_amt
    d.polygon([P(bx0, by0), P(bx0 - 20 - a * 18, by0 - 26 + a * 34), P(bx0 + 22, by0 + 2)], fill=BOX_LIGHT + (255,))
    d.polygon([P(bx1, by0), P(bx1 + 20 + a * 18, by0 - 26 + a * 34), P(bx1 - 22, by0 + 2)], fill=BOX_LIGHT + (255,))


def draw_box_front(img, progress, label):
    d = ImageDraw.Draw(img)
    bx0, bx1, by0, by1 = 46, 194, 96, 134
    d.rounded_rectangle([P(bx0, by0), P(bx1, by1)], radius=sc(4), fill=BOX + (255,))
    d.rectangle([P(bx0, by0), P(bx1, by0 + 5)], fill=BOX_LIGHT + (255,))
    d.line([P(bx0, by0 + 6), P(bx1, by0 + 6)], fill=BOX_DARK + (255,), width=sc(1.2))
    # tape + a tiny paw sticker
    d.rectangle([P(118, by0 + 4), P(122, by1)], fill=TAPE + (255,))
    draw_paw(d, 166, 116, 7, TAPE, BOX)

    # progress bar
    d.rounded_rectangle([P(20, 127), P(220, 131)], radius=sc(2), fill=BOX_DARK + (255,))
    d.rounded_rectangle([P(20, 127), P(20 + 200 * progress, 131)], radius=sc(2), fill=PURPLE + (255,))
    d.text(P(120, 119), label, font=F_SMALL, fill=GRAY + (255,), anchor="mm")


def draw_paw(d, cx, cy, r, fill, outline=None):
    # pad
    d.ellipse([P(cx - r, cy - r * 0.7), P(cx + r, cy + r * 0.9)], fill=fill + (255,))
    if outline:
        d.ellipse([P(cx - r, cy - r * 0.7), P(cx + r, cy + r * 0.9)], outline=outline + (255,), width=sc(1))
    # toes
    for dx, dy, rr in [(-r * 0.95, -r * 1.05, r * 0.36), (-r * 0.35, -r * 1.35, r * 0.4),
                       (r * 0.35, -r * 1.35, r * 0.4), (r * 0.95, -r * 1.05, r * 0.36)]:
        d.ellipse([P(cx + dx - rr, cy + dy - rr), P(cx + dx + rr, cy + dy + rr)], fill=fill + (255,))


def paste_cat(img, pose, y, scale=0.76):
    cat = gc.render_pose(pose)
    cw, ch = int(gc.W * scale) * SS, int(gc.H * scale) * SS
    cat = cat.resize((cw, ch), Image.LANCZOS)
    img.alpha_composite(cat, (((W * SS) - cw) // 2, int(round(y * SS))))


def stretch_pose(t):
    return gc.Pose(cx=116, base=110, head_dx=8, head_dy=8, body_arch=0.55,
                   lean=4, ear_flat=0.05, eyes="closed",
                   eye_scale=1.0, mouth="open", mouth_open=0.45, paw_lift=1.0,
                   tail_angle=52, tail_sway=-10 + t * 14)


def logo_frame(progress, label, pulse=0.0):
    img = background()
    d = ImageDraw.Draw(img)
    # glow
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.text(P(120, 46), "DeepKit", font=F_TITLE, fill=PURPLE + (255,), anchor="mm")
    glow = glow.filter(ImageFilter.GaussianBlur(sc(5)))
    img.alpha_composite(glow)
    d.text(P(120, 46), "DeepKit", font=F_TITLE, fill=WHITE + (255,), anchor="mm")
    d.text(P(120, 46), "DeepKit", font=F_TITLE, fill=PURPLE + (110,), anchor="mm")

    draw_paw(d, 120, 88, 11, PURPLE, WHITE)
    d.text(P(120, 108), "M5StickS3 firmware", font=F_SUB, fill=WHITE + (255,), anchor="mm")
    d.text(P(120, 120), "v5.2  *  Nyx inside", font=F_TINY, fill=GRAY + (255,), anchor="mm")

    d.rounded_rectangle([P(20, 127), P(220, 131)], radius=sc(2), fill=BOX_DARK + (255,))
    d.rounded_rectangle([P(20, 127), P(20 + 200 * progress, 131)], radius=sc(2), fill=PURPLE + (255,))
    return img


def make_frames():
    frames = []
    # 0..3: cat peeks out of the box
    for i in range(4):
        img = background()
        draw_box_back(img, 0.0)
        paste_cat(img, gc.Pose(head_dy=4 + i * 0.4, eyes="open", mouth="smile",
                               tail_angle=8, tail_sway=-4 + i * 3), 22 - i * 1.5)
        draw_box_front(img, 0.08 + i * 0.06, "Preparing files...")
        frames.append(img)

    # 4..6: jump out
    for i in range(3):
        t = i / 2.0
        img = background()
        draw_box_back(img, 0.35 + t * 0.45)
        # motion lines
        d = ImageDraw.Draw(img)
        for k in range(4):
            y = 40 + k * 14
            d.line([P(24 + k * 3, y), P(40 + k * 3, y + 4)], fill=PURPLE + (120,), width=sc(1.4))
            d.line([P(216 - k * 3, y), P(200 - k * 3, y + 4)], fill=PURPLE + (120,), width=sc(1.4))
        paste_cat(img, gc.Pose(head_dy=-2, body_arch=0.35, paw_lift=0.45 + t * 0.2,
                               eyes="open", mouth="open", tail_angle=38, tail_sway=-8 + t * 10),
                  18 - t * 24)
        draw_box_front(img, 0.32 + i * 0.05, "Boing!")
        frames.append(img)

    # 7..9: stretch
    for i in range(3):
        t = i / 2.0
        img = background()
        draw_box_back(img, 0.9)
        d = ImageDraw.Draw(img)
        for k in range(3):
            d.line([P(28, 70 + k * 8), P(14, 64 + k * 8)], fill=BLUE + (110,), width=sc(1.2))
            d.line([P(212, 70 + k * 8), P(226, 64 + k * 8)], fill=BLUE + (110,), width=sc(1.2))
        paste_cat(img, stretch_pose(t), -8)
        draw_box_front(img, 0.5 + i * 0.06, "Stretching...")
        frames.append(img)

    # 10..11: sit / almost ready
    for i in range(2):
        img = background()
        draw_box_back(img, 0.9)
        paste_cat(img, gc.Pose(head_dy=1, eyes="happy", mouth="smile", tail_angle=-24,
                               tail_sway=-6 + i * 8), 6)
        draw_box_front(img, 0.7 + i * 0.07, "Almost ready...")
        frames.append(img)

    # 12..15: logo
    for i in range(4):
        frames.append(logo_frame(0.86 + i * 0.045, "Ready", pulse=i * 0.1))
    return frames


def emit(frames):
    ptrs, sizes = [], []
    lines = ['#include "gen_boot.h"', '']
    for i, im in enumerate(frames):
        small = im.resize((W, H), Image.LANCZOS)
        data = gc.rle_encode(gc.quantize(small, W, H), W, H)
        sizes.append(len(data))
        lines.append("static const uint8_t BOOT_f%d[] PROGMEM = {%s};" % (i, gc.carr(data)))
        ptrs.append("BOOT_f%d" % i)
    lines.append("const BootFrame BOOT_FRAMES[] = {%s};" %
                 ",".join("{%s,%d}" % (p, sizes[i]) for i, p in enumerate(ptrs)))
    lines.append("const int BOOT_FRAME_COUNT = %d;" % len(frames))
    pal = [gc.c565(BG_TOP)] + [gc.c565(gc.PAL_RGB[i]) for i in range(1, 16)]
    lines.append("const uint16_t BOOT_PAL565[16] = {%s};" % ",".join("0x%04X" % c for c in pal))
    open(os.path.join(OUT_FW, "gen_boot.cpp"), "w").write("\n".join(lines) + "\n")

    header = """// Generated by tools/gen_boot.py - do not edit by hand.
#pragma once
#include <stdint.h>
#include <pgmspace.h>

#define BOOT_W %d
#define BOOT_H %d

struct BootFrame { const uint8_t* rle; uint16_t len; };
extern const BootFrame BOOT_FRAMES[];
extern const int BOOT_FRAME_COUNT;
extern const uint16_t BOOT_PAL565[16];
""" % (W, H)
    open(os.path.join(OUT_FW, "gen_boot.h"), "w").write(header)
    print("boot: %d frames, %.1f KB RLE" % (len(frames), sum(sizes) / 1024))


def previews(frames):
    picks = [(0, "box"), (5, "jump"), (8, "stretch"), (12, "logo")]
    for i, name in picks:
        frames[i].convert("RGB").resize((W * 2, H * 2), Image.NEAREST).save(
            os.path.join(OUT_SHOTS, "boot_%s.png" % name))
    sheet = Image.new("RGB", (W * 4, H * 4), BG_TOP)
    for i, im in enumerate(frames):
        sheet.paste(im.convert("RGB").resize((W, H)), ((i % 4) * W, (i // 4) * H))
    sheet.resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT_SHOTS, "boot_sheet.png"))
    print("boot previews ->", OUT_SHOTS)


if __name__ == "__main__":
    frames = make_frames()
    emit(frames)
    previews(frames)
