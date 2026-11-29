#!/usr/bin/env python3
"""Reference-driven Nyx sprites.

The user supplied three pixel/ASCII cat references at the repo root.  This
module turns them into 232x118 transparent sprites without redrawing the cat:
the original black silhouette, white ASCII details, pose and proportions are
kept.  Eyes are tinted blue, a 1px purple rim keeps the black cat readable on
the dark UI, and hiss/bite/sleep/happy are small overlays on the same face.
"""
import math
import os
from collections import deque

from PIL import Image, ImageDraw, ImageFont

import gen_cat as gc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_BOX = os.path.join(ROOT, "..", "ascii-art-of-a-cat-v0-c4w0219qqetb1.jpg")
REF_STRETCH = os.path.join(
    ROOT, "..",
    "playful-black-pixel-art-cat-stretching-retro-8-bit-digital-design-isolated-on-white-background-vintage-animal-illustration-vector.jpg",
)
REF_SIT = os.path.join(
    ROOT, "..",
    "retro-pixel-black-cat-sitting-glitch-graphic-vintage-digital-art-pixelated-feline-illustration-minimalist-8-bit-animal-icon-vector.jpg",
)

FUR = (20, 22, 36)
SHADOW = gc.PAL_RGB[gc.C["shadow"]]
RIM = (78, 66, 128)
WHITE = gc.PAL_RGB[gc.C["white"]]
IRIS = gc.PAL_RGB[gc.C["iris"]]
GLINT = gc.PAL_RGB[gc.C["glint"]]
MOUTH = gc.PAL_RGB[gc.C["mouth"]]
TONGUE = gc.PAL_RGB[gc.C["tongue"]]
ACCENT = gc.PAL_RGB[gc.C["accent"]]
GRAY = gc.PAL_RGB[gc.C["gray"]]
FUR_HI = gc.PAL_RGB[gc.C["fur_hi"]]


class Sprite:
    def __init__(self, img, eyes, ox, oy):
        self.img = img
        self.eyes = eyes  # boxes in canvas coordinates
        self.ox = ox
        self.oy = oy


def _bbox_dark(gray, limit=200):
    w, h = gray.size
    px = gray.load()
    x0, y0, x1, y1 = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if px[x, y] < limit:
                if x < x0: x0 = x
                if x > x1: x1 = x
                if y < y0: y0 = y
                if y > y1: y1 = y
    if x1 < x0 or y1 < y0:
        return (0, 0, w, h)
    return (max(0, x0 - 2), max(0, y0 - 2), min(w, x1 + 3), min(h, y1 + 3))


def _components(mask, w, h, min_area=3):
    seen = [[False] * w for _ in range(h)]
    out = []
    for y in range(h):
        for x in range(w):
            if not mask[y][x] or seen[y][x]:
                continue
            q = deque([(x, y)])
            seen[y][x] = True
            pts = []
            while q:
                cx, cy = q.popleft()
                pts.append((cx, cy))
                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                    if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            if len(pts) < min_area:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            out.append((min(xs), min(ys), max(xs), max(ys), len(pts)))
    return out


def load_sprite(path, cw=232, ch=118, max_w=None, max_h=None):
    src = Image.open(path).convert("L")
    src = src.crop(_bbox_dark(src))
    max_w = max_w or cw
    max_h = max_h or ch
    scale = min(max_w / src.width, max_h / src.height)
    nw, nh = max(1, int(round(src.width * scale))), max(1, int(round(src.height * scale)))
    src = src.resize((nw, nh), Image.LANCZOS)
    px = src.load()

    white = [[px[x, y] > 225 for x in range(nw)] for y in range(nh)]
    silhouette = [[False] * nw for _ in range(nh)]
    detail = [[False] * nw for _ in range(nh)]

    # Flood the outside white through the border.  Anything not reached is the
    # cat/box, including the white ASCII details enclosed by the silhouette.
    bg = [[False] * nw for _ in range(nh)]
    q = deque()
    for x in range(nw):
        for y in (0, nh - 1):
            if white[y][x] and not bg[y][x]:
                bg[y][x] = True
                q.append((x, y))
    for y in range(nh):
        for x in (0, nw - 1):
            if white[y][x] and not bg[y][x]:
                bg[y][x] = True
                q.append((x, y))
    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < nw and 0 <= ny < nh and white[ny][nx] and not bg[ny][nx]:
                bg[ny][nx] = True
                q.append((nx, ny))
    for y in range(nh):
        for x in range(nw):
            silhouette[y][x] = not bg[y][x]
            detail[y][x] = silhouette[y][x] and px[x, y] > 150

    comps = _components(detail, nw, nh, 4)
    eyes = []
    cand = [
        c for c in comps
        if c[4] >= 8 and c[1] < nh * 0.45 and (c[2] - c[0]) >= 3
        and (c[3] - c[1]) >= 2 and (c[3] - c[1]) <= nh * 0.18
        and (c[2] - c[0]) >= (c[3] - c[1]) * 0.55
    ]
    cand.sort(key=lambda c: c[4], reverse=True)
    eyes = cand[:2]
    if len(eyes) < 2:
        eyes = sorted([c for c in comps if c[1] < nh * 0.5], key=lambda c: c[4], reverse=True)[:2]

    ox = (cw - nw) // 2
    oy = ch - nh
    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    p = out.load()
    eye_set = set()
    for (x0, y0, x1, y1, _a) in eyes:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if detail[y][x]:
                    eye_set.add((x, y))

    for y in range(nh):
        for x in range(nw):
            if not silhouette[y][x]:
                continue
            if (x, y) in eye_set:
                col = IRIS
            elif detail[y][x]:
                col = WHITE
            else:
                col = FUR
            p[ox + x, oy + y] = col + (255,)

    # 1px rim around the silhouette so the black cat reads on the dark UI.
    for y in range(nh):
        for x in range(nw):
            if silhouette[y][x]:
                continue
            near = False
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < nw and 0 <= ny < nh and silhouette[ny][nx]:
                    near = True
                    break
            if near:
                p[ox + x, oy + y] = RIM + (255,)

    # Eye glints: two bright pixels at the top-left of each iris.
    for (x0, y0, x1, y1, _a) in eyes:
        for gx, gy in ((x0, y0), (x0 + 1, y0), (x0, y0 + 1)):
            if 0 <= gx < nw and 0 <= gy < nh and detail[gy][gx]:
                p[ox + gx, oy + gy] = GLINT + (255,)

    if os.environ.get("REF_DEBUG"):
        print("sprite", os.path.basename(path), "size", nw, nh, "eyes", eyes)
        print("components", sorted(comps, key=lambda c: c[4], reverse=True)[:8])
    eye_boxes = [(ox + e[0], oy + e[1], ox + e[2], oy + e[3]) for e in eyes]
    return Sprite(out, eye_boxes, ox, oy)


def _face(eyes):
    if len(eyes) < 2:
        return None
    x1 = min(e[0] for e in eyes)
    y1 = min(e[1] for e in eyes)
    x2 = max(e[2] for e in eyes)
    y2 = max(e[3] for e in eyes)
    return x1, y1, x2, y2


def draw_eyes_narrow(img, eyes):
    d = ImageDraw.Draw(img)
    for x0, y0, x1, y1 in eyes:
        h = max(1, y1 - y0)
        d.rectangle([x0, y0, x1, y0 + h // 2], fill=FUR + (255,))
        d.line([x0, y0 + h // 2, x1, y0 + h // 2], fill=IRIS + (255,), width=1)


def draw_eyes_closed(img, eyes):
    d = ImageDraw.Draw(img)
    for x0, y0, x1, y1 in eyes:
        d.rectangle([x0, y0, x1, y1], fill=FUR + (255,))
        d.line([x0, (y0 + y1) // 2, x1, (y0 + y1) // 2], fill=FUR_HI + (255,), width=1)


def draw_eyes_happy(img, eyes):
    d = ImageDraw.Draw(img)
    for x0, y0, x1, y1 in eyes:
        d.rectangle([x0, y0, x1, y1], fill=FUR + (255,))
        mid = (x0 + x1) // 2
        d.line([x0, y1, mid, y0, x1, y1], fill=IRIS + (255,), width=1)


def draw_mouth(img, eyes, mode="hiss", amount=1.0):
    face = _face(eyes)
    if not face:
        return
    x1, y1, x2, y2 = face
    cx = (x1 + x2) // 2
    span = max(8, x2 - x1)
    eh = max(5, y2 - y1)
    if mode == "bite":
        mw = max(14, int(span * (1.15 + 0.35 * amount)))
        mh = max(8, int(eh * (1.25 + 0.45 * amount)))
    else:
        mw = max(10, int(span * (0.85 + 0.25 * amount)))
        mh = max(6, int(eh * (1.05 + 0.55 * amount)))
    my = y2 + int(eh * 0.75)
    d = ImageDraw.Draw(img)
    d.ellipse([cx - mw // 2, my - mh // 2, cx + mw // 2, my + mh // 2],
              fill=MOUTH + (255,), outline=FUR_HI + (255,))
    # Fangs, top row; a second row for the chomp frame.
    fw = max(2, mw // 7)
    for side in (-1, 1):
        fx = cx + side * (mw // 4)
        d.polygon([(fx - fw, my - mh // 2 + 1), (fx + fw, my - mh // 2 + 1),
                   (fx, my - mh // 2 + max(3, mh // 2))], fill=WHITE + (255,))
    if mode == "bite" and amount > 0.5:
        for side in (-1, 1):
            fx = cx + side * (mw // 3)
            d.polygon([(fx - fw, my + mh // 2 - 1), (fx + fw, my + mh // 2 - 1),
                       (fx, my + mh // 2 - max(3, mh // 2))], fill=WHITE + (255,))
    # Tongue at the bottom of the cavity.
    tw = max(4, mw // 2)
    th = max(3, mh // 3)
    d.ellipse([cx - tw // 2, my + mh // 2 - th, cx + tw // 2, my + mh // 2 - 1],
              fill=TONGUE + (255,))


def draw_ball(img, x, y, r=9):
    d = ImageDraw.Draw(img)
    d.ellipse([x - r, y - r, x + r, y + r], fill=ACCENT + (255,), outline=WHITE + (255,))
    d.ellipse([x - r // 3, y - r // 3, x, y], fill=WHITE + (255,))


def draw_mouse(img, x, y, r=7):
    d = ImageDraw.Draw(img)
    d.ellipse([x - r, y - r // 2, x + r, y + r // 2], fill=GRAY + (255,))
    d.ellipse([x - r, y - r, x - r // 2, y - r // 2], fill=GRAY + (255,))
    d.ellipse([x + r // 2, y - r, x + r, y - r // 2], fill=GRAY + (255,))
    d.line([x + r, y, x + r + 9, y - 3], fill=GRAY + (255,), width=1)
    d.ellipse([x + r - 2, y - 2, x + r, y], fill=WHITE + (255,))


def draw_zzz(img, phase):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(gc.FONT_MONO, 9)
    w, _h = img.size
    for i in range(3):
        a = (phase + i * 0.33) % 1.0
        d.text((w - 24 + i * 7, 18 - int(a * 10)), "Z", font=f, fill=GRAY + (255,))


def draw_hearts(img, phase):
    d = ImageDraw.Draw(img)
    w, _h = img.size
    for i in range(3):
        a = (phase + i * 0.33) % 1.0
        x = w - 42 + i * 14
        y = 32 - int(a * 18)
        s = 3
        d.ellipse([x - s, y - s, x, y], fill=TONGUE + (255,))
        d.ellipse([x, y - s, x + s, y], fill=TONGUE + (255,))
        d.polygon([(x - s, y), (x + s, y), (x, y + s + 1)], fill=TONGUE + (255,))


def shifted(img, dx=0, dy=0):
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(img, (dx, dy))
    return out


def walk_frame(base, phase):
    """Alternating paws + a small bob: a readable, cute walk cycle."""
    out = base.copy()
    bbox = base.getbbox()
    if not bbox:
        return out
    x0, _y0, x1, y1 = bbox
    d = ImageDraw.Draw(out)
    span = max(1, x1 - x0)
    for side in (0, 1):
        lift = 3 if int(phase * 2 + side) % 2 == 0 else 0
        x = x0 + int(span * (0.24 + 0.48 * side))
        y = y1 - 2 - lift
        d.ellipse([x - 4, y - 2, x + 4, y + 2], fill=FUR + (255,),
                  outline=WHITE + (255,))
        d.ellipse([x - 2, y - 1, x + 2, y + 1], fill=GRAY + (255,))
    # faint paw dust behind the cat
    for k in range(2):
        a = (phase + k * 0.5) % 1.0
        x = x0 - 4 - int(a * 10)
        y = y1 - 2
        d.ellipse([x - 2, y - 1, x + 2, y + 1], fill=GRAY + (90,))
    return out


def make_anims(w=174, h=88):
    sit = load_sprite(REF_SIT, w, h)
    stretch = load_sprite(REF_STRETCH, w, h)
    out = {}

    idle = []
    for i in range(8):
        im = sit.img.copy()
        if i in (3, 7):
            draw_eyes_closed(im, sit.eyes)
        im = shifted(im, 0, -1 if i in (2, 6) else (1 if i in (4,) else 0))
        idle.append(im)
    out["Idle"] = (idle, 6)

    hiss = []
    for i in range(8):
        im = sit.img.copy()
        draw_eyes_narrow(im, sit.eyes)
        draw_mouth(im, sit.eyes, "hiss", 0.35 + 0.65 * (0.5 + 0.5 * ((i % 4) / 3.0)))
        hiss.append(shifted(im, -1, 0))
    out["Hiss"] = (hiss, 8)

    bite = []
    for i in range(8):
        im = sit.img.copy()
        draw_eyes_narrow(im, sit.eyes)
        amount = [0.35, 0.65, 1.0, 0.8, 0.45, 1.0, 0.7, 0.3][i]
        draw_mouth(im, sit.eyes, "bite", amount)
        bite.append(shifted(im, -2 + (i % 4), 0))
    out["Bite"] = (bite, 10)

    play = []
    for i in range(10):
        im = sit.img.copy()
        import math
        t = i / 10.0
        bx = int(w * 0.80) + int(math.sin(t * 2 * math.pi) * (w * 0.086))
        by = int(h * 0.78) - int(abs(math.sin(t * 4 * math.pi)) * (h * 0.17))
        draw_ball(im, bx, by, max(5, w // 29))
        play.append(im)
    out["Play"] = (play, 8)

    chase = []
    for i in range(10):
        im = stretch.img.copy()
        import math
        t = i / 10.0
        dx = int(math.sin(t * 2 * math.pi) * 8)
        im = shifted(im, dx, 0)
        draw_mouse(im, int(w * 0.92) - int((t * 1.2 % 1.0) * (w * 0.22)), int(h * 0.88), max(4, w // 38))
        chase.append(im)
    out["Chase"] = (chase, 9)

    sleep = []
    for i in range(6):
        im = sit.img.copy()
        draw_eyes_closed(im, sit.eyes)
        draw_zzz(im, i / 6.0)
        sleep.append(im)
    out["Sleep"] = (sleep, 3)

    happy = []
    for i in range(6):
        im = sit.img.copy()
        draw_eyes_happy(im, sit.eyes)
        draw_hearts(im, i / 6.0)
        happy.append(im)
    out["Happy"] = (happy, 5)

    walk = []
    for i in range(10):
        phase = i / 10.0
        bob = [0, -1, -2, -1, 0, -1, -2, -1, 0, 0][i]
        lean = [0, 1, 1, 0, -1, -1, 0, 1, 0, 0][i]
        im = walk_frame(sit.img, phase)
        im = shifted(im, lean, bob)
        walk.append(im)
    out["Walk"] = (walk, 9)
    return out
