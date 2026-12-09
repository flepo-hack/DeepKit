#!/usr/bin/env python3
"""Render the DeepKit menu catalog from the real source labels.

The pictures use the same list/grid/carousel layout as the firmware preview
(tools/deepkit_preview.py) and the shared icon set. This is a host-side
catalog: it proves what the menus contain and how they are grouped, not what
the panel pixels look like on hardware.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deepkit_preview as dp

ROOT = dp.ROOT
OUT = dp.OUT

MENUS = [
    ("WiFi", "src/core/menu_items/WifiMenu.cpp"),
    ("Bluetooth", "src/core/menu_items/BleMenu.cpp"),
    ("RF", "src/core/menu_items/RFMenu.cpp"),
    ("NRF24", "src/core/menu_items/NRF24.cpp"),
    ("LoRa", "src/core/menu_items/LoRaMenu.cpp"),
    ("FM", "src/core/menu_items/FMMenu.cpp"),
    ("IR Remote", "src/core/menu_items/IRMenu.cpp"),
    ("Ethernet", "src/core/menu_items/EthernetMenu.cpp"),
    ("GPS", "src/core/menu_items/GpsMenu.cpp"),
    ("RFID", "src/core/menu_items/RFIDMenu.cpp"),
    ("Files", "src/core/menu_items/FileMenu.cpp"),
    ("Scripts", "src/core/menu_items/ScriptsMenu.cpp"),
    ("Clock", "src/core/menu_items/ClockMenu.cpp"),
    ("Extras", "src/core/menu_items/OthersMenu.cpp"),
    ("Pin Tools", "src/core/menu_items/WireToolsMenu.cpp"),
    ("System", "src/core/menu_items/ConfigMenu.cpp"),
    ("WiFi Attacks", "src/modules/wifi/wifi_atks.cpp"),
    ("Epson Projector", "src/modules/ir/epson_ir.cpp"),
]


def parse_labels(path):
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return []
    txt = open(full, encoding="utf-8", errors="ignore").read()
    out = []
    for m in re.finditer(r'\{\s*"([^"\n]{1,48})"\s*,', txt):
        s = m.group(1)
        if not s or s.startswith(("http", "WIFI:", "Bruce", "DeepKit")):
            continue
        if s in out:
            continue
        out.append(s)
    return out


def slug(title):
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def main():
    os.makedirs(OUT, exist_ok=True)
    screens = []
    catalog = []
    for title, path in MENUS:
        labels = parse_labels(path)
        if not labels:
            print("skip", title, "(no labels)")
            continue
        pages = max(1, (len(labels) + 4) // 5)
        for page in range(pages):
            img = dp.list_menu(title, labels, selected=0, page=page)
            name = "menu_%s_p%d" % (slug(title), page + 1)
            dp.finish(img, name)
            screens.append((title + (" %d" % (page + 1) if pages > 1 else ""), img))
        catalog.append((title, len(labels), pages))

    # Main screens, rendered fresh so the contact sheet is self-contained.
    extras = [
        ("Boot", dp.boot()),
        ("Home / Nyx", dp.home()),
        ("Category rail", dp.home(rail=True, rail_sel=4)),
        ("All apps grid", dp.grid_menu(["Wireless", "IR Remote", "Files", "Hardware", "Nyx", "System"], 4)),
        ("List menu", dp.list_menu("System", ["Clock", "Brightness", "Web UI", "Deep Sleep", "Flip Screen", "Display & UI", "Power"], 4)),
        ("Carousel", dp.carousel("System", ["Clock", "Brightness", "Web UI", "Deep Sleep", "Flip Screen", "Display & UI", "Power"], 2)),
        ("Dialog", dp.dialog("Power", "Power Off Device?", ("No", "Yes"))),
        ("Deep sleep", dp.deep_sleep()),
    ]
    for title, img in extras:
        # The canonical individual renders come from deepkit_preview.py; these
        # copies exist only for the contact sheet.
        screens.append((title, img))

    # Contact sheet: 4 columns, 240x135 thumbs with captions.
    cols = 4
    thumb_w, thumb_h = 240, 135
    cap = 16
    rows = (len(screens) + cols - 1) // cols
    from PIL import Image, ImageDraw, ImageFont
    sheet = Image.new("RGB", (cols * thumb_w, rows * (thumb_h + cap)), (6, 8, 16))
    draw = ImageDraw.Draw(sheet)
    try:
        fnt = ImageFont.truetype(dp.FONT, 11)
    except Exception:
        fnt = None
    def thumb(img):
        if img.size == (thumb_w, thumb_h):
            return img
        scale = min(thumb_w / img.width, thumb_h / img.height)
        w, h = max(1, int(img.width * scale)), max(1, int(img.height * scale))
        out = Image.new("RGB", (thumb_w, thumb_h), (0, 0, 0))
        out.paste(img.resize((w, h), Image.LANCZOS), ((thumb_w - w) // 2, (thumb_h - h) // 2))
        return out

    for i, (title, img) in enumerate(screens):
        c, r = i % cols, i // cols
        x, y = c * thumb_w, r * (thumb_h + cap)
        sheet.paste(thumb(img), (x, y))
        draw.text((x + 6, y + thumb_h + 2), title, fill=(220, 225, 240), font=fnt)
    sheet.save(os.path.join(OUT, "deepkit_all_menus.png"))

    with open(os.path.join(OUT, "deepkit_all_menus.txt"), "w", encoding="utf-8") as f:
        f.write("DeepKit screen catalog (host renders)\n")
        f.write("=====================================\n\n")
        for title, count, pages in catalog:
            f.write("%-18s %3d items  %d page(s)\n" % (title, count, pages))
        f.write("\nMain screens: boot, home, rail, grid,\n")
        f.write("list, carousel, dialog, deep sleep.\n")
    print("wrote", len(screens), "screens + contact sheet")


if __name__ == "__main__":
    main()
