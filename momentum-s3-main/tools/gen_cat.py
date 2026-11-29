#!/usr/bin/env python3
"""
DeepKit mascot + logo generator.

Renders the DeepKit black cat "Nyx" (idle / hiss / bite / play / chase / sleep /
happy) and the DeepKit boot logo as 4-bit indexed sprites, then emits:

  firmware/MomentumS3/gen_cat.cpp    - PROGMEM RLE cat frames + tables
  firmware/MomentumS3/gen_cat.h
  firmware/MomentumS3/gen_logo.cpp   - PROGMEM RLE logo frames + tables
  firmware/MomentumS3/gen_logo.h
  screenshots/*.png                  - preview renders

Palette index 0 is transparent.  Requires Pillow.
"""
import math
import os
from dataclasses import dataclass

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_FW = os.path.join(ROOT, "firmware", "MomentumS3")
OUT_SHOTS = os.path.join(ROOT, "screenshots")
os.makedirs(OUT_SHOTS, exist_ok=True)

S = 4
W, H = 232, 118

PALETTE = [
    ("none", (0, 0, 0)),
    ("fur", (13, 15, 22)),
    ("shadow", (4, 5, 8)),
    ("fur_mid", (30, 37, 55)),
    ("fur_hi", (62, 56, 105)),
    ("rim", (140, 118, 235)),
    ("white", (242, 248, 255)),
    ("tongue", (228, 100, 132)),
    ("mouth", (44, 8, 22)),
    ("iris_deep", (22, 70, 200)),
    ("iris", (64, 172, 255)),
    ("glint", (180, 244, 255)),
    ("nose", (202, 98, 126)),
    ("accent", (255, 158, 44)),
    ("pupil", (0, 0, 0)),
    ("gray", (152, 162, 184)),
]
PAL_RGB = [p[1] for p in PALETTE]
C = {p[0]: i for i, p in enumerate(PALETTE)}
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def rgb(name, a=255):
    return PAL_RGB[C[name]] + (a,)


def sc(v):
    return int(round(v * S))


def P(x, y):
    return (x * S, y * S)


@dataclass
class Pose:
    cx: float = 116.0
    base: float = 113.0
    head_dx: float = 0.0
    head_dy: float = 0.0
    body_arch: float = 0.0
    lean: float = 0.0
    ear_flat: float = 0.0
    eyes: str = "open"
    eye_scale: float = 1.0
    mouth: str = "smile"
    mouth_open: float = 0.0
    tail_angle: float = 0.0
    tail_sway: float = 0.0
    paw_lift: float = 0.0
    bristle: float = 0.0
    spark: float = 0.0
    ball: tuple | None = None
    mouse: tuple | None = None
    zzz: float = 0.0
    hearts: float = 0.0


def bez(p0, p1, p2, p3, t):
    mt = 1 - t
    return (mt**3*p0[0] + 3*mt*mt*t*p1[0] + 3*mt*t*t*p2[0] + t**3*p3[0],
            mt**3*p0[1] + 3*mt*mt*t*p1[1] + 3*mt*t*t*p2[1] + t**3*p3[1])


def thick_curve(d, pts, color, width):
    for i in range(len(pts) - 1):
        d.line([P(*pts[i]), P(*pts[i + 1])], fill=color, width=sc(width))
    r = width / 2.0
    for p in pts:
        d.ellipse([P(p[0] - r, p[1] - r), P(p[0] + r, p[1] + r)], fill=color)


def tri(d, a, b, c, color):
    d.polygon([P(*a), P(*b), P(*c)], fill=color)


def ell(d, x0, y0, x1, y1, color):
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    d.ellipse([P(x0, y0), P(x1, y1)], fill=color)


def arc(d, box, start, end, color, width):
    d.arc([P(box[0], box[1]), P(box[2], box[3])], start, end, fill=color, width=sc(width))


def head_center(p):
    return p.cx + p.lean + p.head_dx, 54 + p.head_dy


def draw_tail(d, p):
    bx, by = p.cx - 26 + p.lean, p.base - 24
    a = math.radians(-62 + p.tail_angle + p.tail_sway)
    tip = (bx - 52 * math.cos(a), by - 58 * math.sin(a))
    pts = [bez((bx, by), (bx - 34, by - 26), (bx - 64, by - 30), tip, t / 8.0) for t in range(9)]
    thick_curve(d, pts, rgb("fur"), 12)
    thick_curve(d, [(x + 1.4, y + 1.4) for x, y in pts], rgb("shadow"), 5)
    thick_curve(d, pts[:4], rgb("fur_mid"), 4)


def draw_body(d, p):
    cx, base = p.cx + p.lean, p.base
    arch = p.body_arch
    top = 66 - arch * 7
    body = [
        (cx - 36, base - 30 + arch * 4), (cx - 46, base - 10), (cx - 38, base),
        (cx + 38, base), (cx + 46, base - 10), (cx + 36, base - 30 + arch * 4),
        (cx + 24, top), (cx, top - 4), (cx - 24, top),
    ]
    d.polygon([P(*q) for q in body], fill=rgb("fur"))
    ell(d, cx - 26, top + 2, cx + 14, base - 4, rgb("fur_mid"))
    ell(d, cx - 24, top + 6, cx + 2, base - 2, rgb("fur"))
    ell(d, cx - 46, base - 10, cx - 12, base + 1, rgb("fur"))
    ell(d, cx + 12, base - 10, cx + 46, base + 1, rgb("fur"))
    py = base - 6
    lift = p.paw_lift
    ell(d, cx - 30, py - lift * 28, cx - 4, py + 4 - lift * 28, rgb("fur_mid"))
    ell(d, cx + 4, py, cx + 30, py + 4, rgb("fur_mid"))
    for dx in (-22, -16, -10):
        d.line([P(cx + dx, py + 2 - lift * 28), P(cx + dx, py - 2 - lift * 28)],
               fill=rgb("shadow"), width=sc(0.9))
    for dx in (10, 16, 22):
        d.line([P(cx + dx, py + 3), P(cx + dx, py - 1)], fill=rgb("shadow"), width=sc(0.9))


def draw_ears(d, p):
    cx, cy = head_center(p)
    flat = p.ear_flat
    for side in (-1, 1):
        bx, by = cx + side * 20, cy - 26
        tx, ty = cx + side * (30 + flat * 22), cy - (52 - flat * 30)
        mx, my = cx + side * (36 + flat * 4), cy - (30 - flat * 4)
        tri(d, (bx, by), (tx, ty), (mx, my), rgb("fur"))
        ix, iy = cx + side * (26 + flat * 18), cy - (46 - flat * 26)
        tri(d, (bx + side * 3, by - 1), (ix, iy), (cx + side * (32 + flat * 2), my - 1), rgb("fur_mid"))
        tri(d, (bx + side * 5, by - 3), (ix + side * 2, iy + 8),
            (cx + side * (30 + flat * 2), my - 3), rgb("nose"))


def draw_head(d, p):
    cx, cy = head_center(p)
    fluff = []
    for side in (-1, 1):
        fluff += [(cx + side * 28, cy - 12), (cx + side * 38, cy - 1), (cx + side * 33, cy + 4),
                  (cx + side * 39, cy + 12), (cx + side * 30, cy + 17), (cx + side * 24, cy + 27)]
    d.polygon([P(*q) for q in fluff], fill=rgb("fur"))
    ell(d, cx - 33, cy - 31, cx + 33, cy + 29, rgb("fur"))
    ell(d, cx - 18, cy + 6, cx + 18, cy + 26, rgb("fur_mid"))
    ell(d, cx - 15, cy + 10, cx + 15, cy + 24, rgb("fur"))
    # brow highlights (crescents, not rings)
    arc(d, (cx - 27, cy - 24, cx - 6, cy - 5), 200, 320, rgb("fur_mid"), 2.2)
    arc(d, (cx + 6, cy - 24, cx + 27, cy - 5), 220, 340, rgb("fur_mid"), 2.2)


def draw_silhouette(d, p):
    draw_tail(d, p)
    draw_body(d, p)
    draw_ears(d, p)
    draw_head(d, p)


def draw_eyes(d, p):
    cx, cy = head_center(p)
    mode, e = p.eyes, p.eye_scale
    for side in (-1, 1):
        ex, ey = cx + side * 13, cy - 3
        ew, eh = 10 * e, 8 * e
        if mode in ("closed", "happy", "sleep"):
            arc(d, (ex - ew, ey - 2, ex + ew, ey + 9), 200, 340,
                rgb("fur_hi" if mode == "happy" else "fur_mid"), 2.0)
            continue
        if mode == "narrow":
            ew *= 0.9
            eh *= 0.36
        if mode == "angry":
            eh *= 0.82
        ell(d, ex - ew - 1.5, ey - eh - 3, ex + ew + 1.5, ey + eh + 3, rgb("shadow"))
        ell(d, ex - ew, ey - eh, ex + ew, ey + eh, rgb("iris_deep"))
        ell(d, ex - ew * 0.84, ey - eh * 0.84, ex + ew * 0.84, ey + eh * 0.84, rgb("iris"))
        if p.spark > 0:
            d.ellipse([P(ex - ew - 1.6, ey - eh - 1.6), P(ex + ew + 1.6, ey + eh + 1.6)],
                      outline=rgb("glint"), width=sc(0.9))
        pw = max(1.1, ew * (0.2 if mode != "narrow" else 0.15))
        d.ellipse([P(ex - pw, ey - eh * 0.94), P(ex + pw, ey + eh * 0.94)], fill=rgb("pupil"))
        ell(d, ex - ew * 0.6, ey - eh * 0.62, ex - ew * 0.1, ey - eh * 0.12, rgb("glint"))
        if mode == "angry":
            tri(d, (ex - ew - 3, ey - eh - 2), (ex + ew + 3, ey - eh + 3), (ex + ew + 3, ey - eh - 7), rgb("fur"))
            tri(d, (ex - ew - 3, ey - eh + 3), (ex + ew + 3, ey - eh - 2), (ex - ew - 3, ey - eh - 7), rgb("fur"))
        else:
            arc(d, (ex - ew - 1, ey - eh - 4, ex + ew + 1, ey + eh + 2), 185, 355, rgb("fur"), 2.2)


def draw_nose_mouth(d, p):
    cx, cy = head_center(p)
    tri(d, (cx - 4, cy + 10), (cx + 4, cy + 10), (cx, cy + 15), rgb("nose"))
    d.line([P(cx - 4, cy + 10), P(cx, cy + 13), P(cx + 4, cy + 10)], fill=rgb("shadow"), width=sc(0.9))
    m = p.mouth
    if m == "none":
        return
    if m == "smile":
        arc(d, (cx - 9, cy + 15, cx, cy + 24), 20, 160, rgb("fur_hi"), 1.2)
        arc(d, (cx, cy + 15, cx + 9, cy + 24), 20, 160, rgb("fur_hi"), 1.2)
        return
    op = p.mouth_open
    if m in ("open", "snarl"):
        mw, mh = 14 + op * 5, 5 + op * 14
        ell(d, cx - mw, cy + 14, cx + mw, cy + 14 + mh * 2, rgb("mouth"))
        ell(d, cx - mw * 0.6, cy + 17 + mh, cx + mw * 0.6, cy + 15 + mh * 2, rgb("tongue"))
        for side in (-1, 1):
            tri(d, (cx + side * 8, cy + 15), (cx + side * 12, cy + 15),
                (cx + side * 10, cy + 15 + 7 + op * 3), rgb("white"))
            tri(d, (cx + side * 3.5, cy + 15), (cx + side * 6.5, cy + 15),
                (cx + side * 5, cy + 15 + 5), rgb("white"))
        for i in range(-2, 3):
            tx = cx + i * 5
            tri(d, (tx - 2, cy + 14 + mh * 2 - 1), (tx + 2, cy + 14 + mh * 2 - 1),
                (tx, cy + 14 + mh * 2 - 5), rgb("white"))
        d.arc([P(cx - mw, cy + 14), P(cx + mw, cy + 14 + mh * 2)], 0, 360,
              fill=rgb("shadow"), width=sc(1.2))
        if m == "snarl":
            for i in range(3):
                d.line([P(cx - 6 + i * 6, cy + 8), P(cx - 4 + i * 6, cy + 12)],
                       fill=rgb("fur_hi"), width=sc(0.9))
        return
    if m == "teeth":
        mw = 15
        ell(d, cx - mw, cy + 14, cx + mw, cy + 30, rgb("mouth"))
        for i in range(-3, 4):
            tx = cx + i * 4.4
            tri(d, (tx - 2.1, cy + 15), (tx + 2.1, cy + 15), (tx, cy + 22), rgb("white"))
            tri(d, (tx - 2.1, cy + 29), (tx + 2.1, cy + 29), (tx, cy + 23), rgb("white"))
        d.arc([P(cx - mw, cy + 14), P(cx + mw, cy + 30)], 0, 360, fill=rgb("shadow"), width=sc(1.2))


def draw_whiskers(d, p):
    cx, cy = head_center(p)
    for side in (-1, 1):
        for i, (dy, ang) in enumerate(((-2, -8), (2, 0), (6, 8))):
            d.line([P(cx + side * 22, cy + 11 + dy),
                    P(cx + side * 38, cy + 11 + dy + ang * 0.15),
                    P(cx + side * (54 + i * 2), cy + 9 + dy + ang * 0.5)],
                   fill=rgb("white"), width=sc(0.7), joint="curve")


def draw_bristles(d, p):
    if p.bristle <= 0:
        return
    cx, base = p.cx + p.lean, p.base
    n = int(10 + p.bristle * 14)
    for i in range(n):
        a = math.pi * (0.15 + 0.7 * i / max(1, n - 1))
        x = cx + math.cos(a) * (46 + p.bristle * 4)
        y = base - 28 - math.sin(a) * 34
        ln = 4 + p.bristle * 5
        d.line([P(x, y), P(x + math.cos(a) * ln, y - math.sin(a) * ln)],
               fill=rgb("fur_hi"), width=sc(1.0))


def draw_sparks(d, p):
    if p.spark <= 0:
        return
    cx, cy = head_center(p)
    for side in (-1, 1):
        for i in range(3):
            x, y = cx + side * (42 + i * 7), cy + 2 + i * 5
            d.line([P(x, y), P(x + side * (6 + p.spark * 7), y - 5 - i * 2)],
                   fill=rgb("glint"), width=sc(1.1))


def draw_zzz(d, p):
    if p.zzz <= 0:
        return
    cx = p.cx + p.lean
    for i in range(3):
        t = (p.zzz + i * 0.33) % 1.0
        x, y = cx + 34 + t * 26, 42 - t * 30
        z = 4 + i * 1.5
        d.line([P(x, y), P(x + z, y), P(x, y + z), P(x + z, y + z)], fill=rgb("rim"), width=sc(1.0))


def draw_hearts(d, p):
    if p.hearts <= 0:
        return
    cx = p.cx + p.lean
    for i in range(3):
        t = (p.hearts + i * 0.33) % 1.0
        x, y = cx + 26 + t * 22, 36 - t * 26
        s = 3.5
        d.ellipse([P(x - s, y - s), P(x, y)], fill=rgb("nose"))
        d.ellipse([P(x, y - s), P(x + s, y)], fill=rgb("nose"))
        tri(d, (x - s, y - s * 0.4), (x + s, y - s * 0.4), (x, y + s), rgb("nose"))


def draw_ball(d, p):
    if not p.ball:
        return
    x, y, r = p.ball
    d.ellipse([P(x - r, y + r * 0.6), P(x + r, y + r * 1.15)], fill=rgb("shadow"))
    d.ellipse([P(x - r, y - r), P(x + r, y + r)], fill=rgb("accent"))
    d.arc([P(x - r, y - r), P(x + r, y + r)], 40, 140, fill=rgb("white"), width=sc(2.4))
    d.arc([P(x - r, y - r), P(x + r, y + r)], 220, 320, fill=rgb("nose"), width=sc(2.4))
    ell(d, x - r * 0.55, y - r * 0.68, x - r * 0.12, y - r * 0.22, rgb("white"))


def draw_mouse(d, p):
    if not p.mouse:
        return
    x, y, s, flip = p.mouse
    f = -1 if flip else 1

    def mx(dx):
        return x + dx * s * f

    def my(dy):
        return y + dy * s

    d.line([P(mx(-8), my(2)), P(mx(-16), my(4)), P(mx(-22), my(-2)), P(mx(-20), my(-8))],
           fill=rgb("gray"), width=sc(1.2), joint="curve")
    # white rim so the mouse reads on top of the black cat
    ell(d, mx(-10), my(-7), mx(10), my(7), rgb("white"))
    ell(d, mx(-8), my(-5), mx(8), my(5), rgb("gray"))
    ell(d, mx(4), my(-7), mx(17), my(5), rgb("white"))
    ell(d, mx(5), my(-6), mx(16), my(4), rgb("gray"))
    ell(d, mx(5), my(-12), mx(12), my(-4), rgb("white"))
    ell(d, mx(6), my(-11), mx(11), my(-5), rgb("gray"))
    ell(d, mx(11), my(-12), mx(17), my(-4), rgb("white"))
    ell(d, mx(12), my(-11), mx(16), my(-5), rgb("gray"))
    ell(d, mx(11), my(-3), mx(14), my(0), rgb("pupil"))
    ell(d, mx(15), my(1), mx(17), my(3), rgb("nose"))
    ell(d, mx(-3), my(4), mx(1), my(7), rgb("gray"))


def render_pose(p, with_rim=True):
    size = (W * S, H * S)
    sil = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_silhouette(ImageDraw.Draw(sil), p)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    if with_rim:
        a = sil.split()[3]
        glow = Image.new("RGBA", size, rgb("rim"))
        glow.putalpha(a.filter(ImageFilter.GaussianBlur(S * 2.4)).point(lambda v: int(v * 0.30)))
        rim_mask = ImageChops.subtract(a.filter(ImageFilter.MaxFilter(2 * S + 1)), a)
        rim = Image.new("RGBA", size, rgb("rim"))
        rim.putalpha(rim_mask)
        out.alpha_composite(glow)
        out.alpha_composite(rim)
    out.alpha_composite(sil)
    d = ImageDraw.Draw(out)
    draw_bristles(d, p)
    draw_eyes(d, p)
    draw_nose_mouth(d, p)
    draw_whiskers(d, p)
    draw_sparks(d, p)
    draw_ball(d, p)
    draw_mouse(d, p)
    draw_zzz(d, p)
    draw_hearts(d, p)
    return out.filter(ImageFilter.SMOOTH).resize((W, H), Image.LANCZOS)


def quantize(img, w, h):
    out = Image.new("P", (w, h), 0)
    pin, pout = img.convert("RGBA").load(), out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = pin[x, y]
            if a < 96:
                pout[x, y] = 0
                continue
            best, bd = 1, 1 << 30
            for i in range(1, len(PAL_RGB)):
                pr, pg, pb = PAL_RGB[i]
                dr, dg, db = r - pr, g - pg, b - pb
                dd = dr * dr * 3 + dg * dg * 4 + db * db * 2
                if dd < bd:
                    bd, best = dd, i
            pout[x, y] = best
    return out


def rle_encode(img, w, h):
    px = img.load()
    vals = [px[x, y] & 0xF for y in range(h) for x in range(w)]
    out = bytearray()
    i, n = 0, len(vals)
    while i < n:
        v, run = vals[i], 1
        while i + run < n and vals[i + run] == v and run < 255:
            run += 1
        out += bytes((run, v))
        i += run
    return bytes(out)


def carr(data, per=24):
    return ",\n".join(",".join("0x%02x" % b for b in data[i:i + per]) for i in range(0, len(data), per))


def anim_idle(n=8):
    out = []
    for i in range(n):
        t = i / n
        b = math.sin(t * 2 * math.pi)
        out.append(Pose(head_dy=b * 1.2, body_arch=b * 0.12, tail_angle=8,
                        tail_sway=math.sin(t * 2 * math.pi + 0.5) * 10,
                        eyes=("closed" if i in (3, 7) else "open"), mouth="smile"))
    return out


def anim_hiss(n=8):
    out = []
    for i in range(n):
        t = i / n
        pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi)
        out.append(Pose(head_dx=-2, head_dy=2 - pulse * 2, body_arch=0.7 + pulse * 0.3,
                        lean=-3, ear_flat=0.85, eyes="narrow", eye_scale=1.1,
                        mouth="open", mouth_open=0.55 + pulse * 0.45,
                        bristle=0.7 + pulse * 0.3, spark=0.6 + pulse * 0.4,
                        tail_angle=40, tail_sway=-14 + pulse * 8))
    return out


def anim_bite(n=8):
    out = []
    for i in range(n):
        t = i / n
        if t < 0.45:
            open_, lean, mouth = 0.35 + t * 1.4, -6 * (t / 0.45), "open"
        else:
            k = (t - 0.45) / 0.55
            open_, lean, mouth = max(0.0, 1.0 - k * 2.4), -6 + k * 8, ("teeth" if k > 0.35 else "open")
        out.append(Pose(head_dx=-4 + t * 8, head_dy=2, lean=lean, body_arch=0.9,
                        ear_flat=0.9, eyes="angry", mouth=mouth, mouth_open=open_,
                        bristle=0.9, spark=0.3, tail_angle=55, tail_sway=-20))
    return out


def anim_play(n=10):
    out = []
    for i in range(n):
        t = i / n
        bx = 172 + math.sin(t * 2 * math.pi) * 28
        by = 96 - abs(math.sin(t * 4 * math.pi)) * 26
        out.append(Pose(cx=84, base=113, head_dx=6, head_dy=4, body_arch=0.5, lean=6,
                        ear_flat=0.15, eyes="open", eye_scale=1.05, mouth="smile",
                        paw_lift=0.7 + 0.3 * math.sin(t * 4 * math.pi),
                        tail_angle=30, tail_sway=math.sin(t * 2 * math.pi) * 18,
                        ball=(bx, by, 11)))
    return out


def anim_chase(n=10):
    out = []
    for i in range(n):
        t = i / n
        mx = 214 - (t * 1.2 % 1.0) * 78
        pounce = math.sin(((t - 0.45) / 0.4) * math.pi) if 0.45 < t < 0.85 else 0.0
        out.append(Pose(cx=90 + pounce * 26, base=113 - pounce * 10,
                        head_dx=8 + pounce * 6, head_dy=6 - pounce * 6,
                        body_arch=0.6 + pounce * 0.4, lean=8, ear_flat=0.1,
                        eyes="open", eye_scale=1.05, mouth="smile", paw_lift=pounce * 0.8,
                        tail_angle=20, tail_sway=math.sin(t * 2 * math.pi) * 20,
                        mouse=(mx, 104, 1.25, mx > 160)))
    return out


def anim_sleep(n=6):
    out = []
    for i in range(n):
        t = i / n
        b = math.sin(t * 2 * math.pi)
        out.append(Pose(head_dy=9 + b * 0.8, head_dx=-4, body_arch=-0.2, ear_flat=0.25,
                        eyes="sleep", mouth="none", tail_angle=-6, tail_sway=b * 4,
                        zzz=(t * 0.8) % 1.0))
    return out


def anim_happy(n=6):
    out = []
    for i in range(n):
        t = i / n
        out.append(Pose(head_dy=-1 + math.sin(t * 2 * math.pi) * 0.8, body_arch=-0.1,
                        ear_flat=0.0, eyes="happy", mouth="smile", tail_angle=-30,
                        tail_sway=math.sin(t * 2 * math.pi) * 14, hearts=(t * 0.7) % 1.0))
    return out


ANIMS = [
    ("Idle", anim_idle, 6), ("Hiss", anim_hiss, 8), ("Bite", anim_bite, 10),
    ("Play", anim_play, 8), ("Chase", anim_chase, 9), ("Sleep", anim_sleep, 3),
    ("Happy", anim_happy, 5),
]

LW, LH = 240, 135


def render_logo(pulse=0.0):
    img = Image.new("RGBA", (LW * S, LH * S), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)

    def pp(x, y):
        return (x * S, y * S)

    for yy in range(0, LH, 2):
        k = yy / LH
        d.rectangle([0, yy * S, LW * S, (yy + 2) * S],
                    fill=(int(6 + 6 * k), int(10 + 10 * k), int(24 + 14 * k), 255))
    for gx in range(0, LW, 16):
        d.line([pp(gx, 0), pp(gx, LH)], fill=(16, 24, 44, 255), width=1)
    for gy in range(0, LH, 16):
        d.line([pp(0, gy), pp(LW, gy)], fill=(16, 24, 44, 255), width=1)

    px, py = 58, 78
    for (tx, ty, rw, rh) in [(-30, -34, 11, 13), (-10, -44, 12, 14), (12, -43, 12, 14), (31, -31, 11, 13)]:
        d.ellipse([pp(px + tx - rw, py + ty - rh), pp(px + tx + rw, py + ty + rh)], fill=(20, 62, 150, 255))
        d.ellipse([pp(px + tx - rw + 2, py + ty - rh + 2), pp(px + tx + rw - 2, py + ty + rh - 2)],
                  fill=(64, 172, 255, 255))
        d.ellipse([pp(px + tx - 4, py + ty - 6), pp(px + tx + 1, py + ty + 1)], fill=(180, 244, 255, 255))
    d.ellipse([pp(px - 34, py - 8), pp(px + 34, py + 24)], fill=(20, 62, 150, 255))
    d.ellipse([pp(px - 31, py - 5), pp(px + 31, py + 21)], fill=(64, 172, 255, 255))
    d.ellipse([pp(px - 12, py - 1), pp(px - 4, py + 9)], fill=(180, 244, 255, 255))
    for (a, b, c) in [((px - 34, py + 8), (px - 58, py + 8), (px - 58, py + 24)),
                      ((px + 34, py + 8), (px + 52, py + 8), (px + 52, py - 6)),
                      ((px, py + 24), (px, py + 40), (px - 16, py + 40)),
                      ((px - 20, py + 24), (px - 20, py + 40), (px - 30, py + 40))]:
        d.line([pp(*a), pp(*b), pp(*c)], fill=(104, 140, 196, 255), width=2 * S)
        d.ellipse([pp(c[0] - 2.5, c[1] - 2.5), pp(c[0] + 2.5, c[1] + 2.5)], fill=(180, 244, 255, 255))

    fb = ImageFont.truetype(FONT_BOLD, 30 * S)
    fm = ImageFont.truetype(FONT_MONO, 8 * S)
    title = "DEEPKIT"
    d.text(pp(98, 44), title, font=fb, fill=(20, 62, 150, 255))
    d.text(pp(96, 42), title, font=fb, fill=(242, 248, 255, 255))
    tw = d.textlength(title, font=fb) / S
    d.rectangle([pp(97, 76), pp(97 + tw, 79)], fill=(64, 172, 255, 255))
    d.text(pp(97, 84), "M5STICKS3  //  FLIPPER-CLASS", font=fm, fill=(104, 140, 196, 255))
    d.text(pp(97, 96), "HARDWARE TOOLKIT  v5.0", font=fm, fill=(64, 172, 255, 255))

    for yy in range(0, LH, 3):
        d.line([pp(0, yy), pp(LW, yy)], fill=(0, 0, 0, 28), width=1)
    return img.resize((LW, LH), Image.LANCZOS)


def c565(c):
    r, g, b = c
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def gen_cat_h():
    pal = ", ".join("0x%04X" % c565(PAL_RGB[i]) for i in range(16))
    return """// Generated by tools/gen_cat.py - do not edit by hand.
#pragma once
#include <stdint.h>
#include <pgmspace.h>

#define CAT_W %d
#define CAT_H %d

struct CatFrame { const uint8_t* rle; uint16_t len; };
struct CatAnim { const char* name; const CatFrame* frames; uint8_t count; uint8_t fps; };

extern const CatAnim CAT_ANIMS[];
extern const int CAT_ANIM_COUNT;

// 16-entry palette (RGB565). Index 0 is transparent.
static const uint16_t CAT_PAL565[16] = {%s};
""" % (W, H, pal)


def gen_logo_h():
    return """// Generated by tools/gen_cat.py - do not edit by hand.
#pragma once
#include <stdint.h>
#include <pgmspace.h>

#define LOGO_W %d
#define LOGO_H %d

struct LogoFrame { const uint8_t* rle; uint16_t len; };
extern const LogoFrame LOGO_FRAMES[];
extern const int LOGO_FRAME_COUNT;
""" % (LW, LH)


def preview_cat(frames, path, scale=3):
    pal_img = quantize(render_pose(frames[0]), W, H)
    rgbimg = Image.new("RGB", (W, H), (7, 11, 24))
    px, q = rgbimg.load(), pal_img.load()
    for y in range(H):
        for x in range(W):
            if q[x, y]:
                px[x, y] = PAL_RGB[q[x, y]]
    rgbimg.resize((W * scale, H * scale), Image.NEAREST).save(path)


def main():
    frames = {name: fn() for name, fn, _fps in ANIMS}
    lines = ["// Generated by tools/gen_cat.py - do not edit by hand.",
             '#include "gen_cat.h"', "", "// 4-bit RLE: [count][palette index]", ""]
    recs = []
    total = 0
    for name, _fn, fps in ANIMS:
        key = name.upper()
        ptrs, sizes = [], []
        for i, pose in enumerate(frames[name]):
            data = rle_encode(quantize(render_pose(pose), W, H), W, H)
            total += len(data)
            sizes.append(len(data))
            lines.append("static const uint8_t CAT_%s_f%d[] PROGMEM = {%s};" % (key, i, carr(data)))
            ptrs.append("CAT_%s_f%d" % (key, i))
        lines.append("static const CatFrame CAT_%s_frames[] = {%s};" % (
            key, ",".join("{%s,%d}" % (p, sizes[i]) for i, p in enumerate(ptrs))))
        recs.append('{"%s",CAT_%s_frames,%d,%d}' % (name, key, len(frames[name]), fps))
    lines += ["", "const CatAnim CAT_ANIMS[] = {\n" + ",\n".join(recs) + "};",
              "const int CAT_ANIM_COUNT = %d;" % len(ANIMS), ""]
    with open(os.path.join(OUT_FW, "gen_cat.cpp"), "w") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(OUT_FW, "gen_cat.h"), "w") as f:
        f.write(gen_cat_h())
    print("cat: %d frames, %.1f KB RLE" % (sum(len(v) for v in frames.values()), total / 1024))

    logo_frames = [render_logo(p) for p in (0.0, 0.5, 1.0)]
    llines = ["// Generated by tools/gen_cat.py - do not edit by hand.",
              '#include "gen_logo.h"', "", "// 4-bit RLE: [count][palette index]", ""]
    lptrs, lsizes = [], []
    for i, im in enumerate(logo_frames):
        data = rle_encode(quantize(im, LW, LH), LW, LH)
        lsizes.append(len(data))
        llines.append("static const uint8_t LOGO_f%d[] PROGMEM = {%s};" % (i, carr(data)))
        lptrs.append("LOGO_f%d" % i)
    llines.append("const LogoFrame LOGO_FRAMES[] = {%s};" %
                  ",".join("{%s,%d}" % (p, lsizes[i]) for i, p in enumerate(lptrs)))
    llines.append("const int LOGO_FRAME_COUNT = %d;" % len(logo_frames))
    with open(os.path.join(OUT_FW, "gen_logo.cpp"), "w") as f:
        f.write("\n".join(llines) + "\n")
    with open(os.path.join(OUT_FW, "gen_logo.h"), "w") as f:
        f.write(gen_logo_h())
    print("logo: %d frames, %.1f KB RLE" % (len(logo_frames), sum(lsizes) / 1024))

    for name in frames:
        preview_cat(frames[name], os.path.join(OUT_SHOTS, "cat_%s.png" % name.lower()))
    sheet = Image.new("RGB", (W * 3, H * 3), (7, 11, 24))
    for i, name in enumerate(list(frames)[:9]):
        im = Image.open(os.path.join(OUT_SHOTS, "cat_%s.png" % name.lower())).resize((W, H))
        sheet.paste(im, ((i % 3) * W, (i // 3) * H))
    sheet.resize((W * 3 * 2, H * 3 * 2), Image.NEAREST).save(os.path.join(OUT_SHOTS, "cat_sheet.png"))
    for i, im in enumerate(logo_frames):
        im.convert("RGB").resize((LW * 2, LH * 2), Image.NEAREST).save(
            os.path.join(OUT_SHOTS, "logo_%d.png" % i))
    print("previews ->", OUT_SHOTS)


if __name__ == "__main__":
    print("legacy generator - use tools/gen_cat_ref.py")
