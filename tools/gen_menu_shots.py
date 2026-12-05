#!/usr/bin/env python3
"""Render every DeepKit menu from the real source labels.

This is a host-side preview: it reads the labels out of the C++ menu files and
draws them with the same palette as deepkit_preview.py. It does not prove
on-device rendering, but it is a complete visual catalog of what the menus
contain.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deepkit_preview as dp

ROOT = dp.ROOT
OUT = os.path.join(ROOT, "screenshots")

MENUS = [
    ("WiFi", "src/core/menu_items/WifiMenu.cpp"),
    ("Bluetooth", "src/core/menu_items/BleMenu.cpp"),
    ("RF", "src/core/menu_items/RFMenu.cpp"),
    ("NRF24", "src/core/menu_items/NRF24.cpp"),
    ("LoRa", "src/core/menu_items/LoRaMenu.cpp"),
    ("FM", "src/core/menu_items/FMMenu.cpp"),
    ("IR", "src/core/menu_items/IRMenu.cpp"),
    ("Ethernet", "src/core/menu_items/EthernetMenu.cpp"),
    ("GPS", "src/core/menu_items/GpsMenu.cpp"),
    ("RFID", "src/core/menu_items/RFIDMenu.cpp"),
    ("Files", "src/core/menu_items/FileMenu.cpp"),
    ("Scripts", "src/core/menu_items/ScriptsMenu.cpp"),
    ("Clock", "src/core/menu_items/ClockMenu.cpp"),
    ("Others", "src/core/menu_items/OthersMenu.cpp"),
    ("Wire Tools", "src/core/menu_items/WireToolsMenu.cpp"),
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


def menu_screen(title, labels, page=0):
    img, d = dp.new_screen()
    dp.status_bar(d, title)
    per = 9
    start = page * per
    chunk = labels[start:start + per]
    y = 15
    for i, label in enumerate(chunk):
        sel = (i == 0 and page == 0)
        if sel:
            d.rounded_rectangle(
                [5 * dp.SS, (y - 1) * dp.SS, (dp.W - 5) * dp.SS, (y + 10) * dp.SS],
                radius=3 * dp.SS,
                fill=dp.PRI,
            )
        d.rounded_rectangle(
            [5 * dp.SS, (y - 1) * dp.SS, (dp.W - 5) * dp.SS, (y + 10) * dp.SS],
            radius=3 * dp.SS,
            outline=dp.SEC if sel else dp.DIM,
            width=max(1, dp.SS // 2),
        )
        dp.glyph(d, 7, y, label, dp.SEC if sel else dp.PRI, dp.PRI if sel else dp.BG)
        dp.text(d, (20, y), label[:30], dp.SEC, 6.3, sel)
        y += 12
    total = (len(labels) + per - 1) // per
    if total > 1:
        dp.text(d, (dp.W - 42, dp.H - 11), f"{page + 1}/{total}", dp.SEC, 5.0)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    shots = []
    index = []
    for title, path in MENUS:
        labels = parse_labels(path)
        if not labels:
            print("skip", title, "(no labels)")
            continue
        pages = max(1, (len(labels) + 8) // 9)
        for p in range(pages):
            name = f"menu_{slug(title)}_p{p + 1}"
            shots.append((name, menu_screen(title, labels, p)))
            index.append((name, title, labels[p * 9:(p + 1) * 9]))

    specials = [
        ("menu_boot_logo", "Boot logo", dp.screen_boot_logo()),
        ("menu_home", "Nyx: home", dp.screen_home()),
        ("menu_nyx_idle", "Nyx: idle", dp.screen_nyx_idle()),
        ("menu_nyx_play", "Nyx: yarn ball", dp.screen_nyx_play()),
        ("menu_nyx_sleep", "Nyx: sleep", dp.screen_nyx_sleep()),
        ("menu_nyx_groom", "Nyx: licking paw", dp.screen_nyx_groom()),
        ("menu_nyx_hiss", "Nyx: hiss", dp.screen_nyx_hiss()),
        ("menu_nyx_menu", "Nyx: category rail", dp.screen_nyx_menu()),
        ("menu_home_grid", "All apps: category tiles", dp.screen_home_grid()),
        ("menu_epson", "Epson Projector (styled)", dp.screen_epson()),
        ("menu_webui", "Web UI info", dp.screen_webui()),
        ("menu_system", "System (styled)", dp.screen_system()),
        ("menu_deep_sleep", "Deep Sleep", dp.screen_sleep_info()),
    ]
    for name, title, img in specials:
        shots.append((name, img))
        index.append((name, title, []))

    saved = [dp.finish(img, name, OUT) for name, img in shots]

    pad = 12
    cap = 14
    cols = 4
    rows = (len(shots) + cols - 1) // cols
    sheet = dp.Image.new("RGB", (cols * (dp.W + pad) + pad, rows * (dp.H + pad + cap) + pad), (6, 9, 16))
    sd = dp.ImageDraw.Draw(sheet)
    capfont = dp.caption_font(10)
    for i, ((name, _), img) in enumerate(zip(shots, saved)):
        c = i % cols
        r = i // cols
        x = pad + c * (dp.W + pad)
        y = pad + r * (dp.H + pad + cap)
        sheet.paste(img, (x, y))
        sd.rectangle([x - 1, y - 1, x + dp.W, y + dp.H], outline=(45, 70, 100), width=1)
        sd.text((x, y + dp.H + 2), name.replace("menu_", "").replace("_", " "),
                font=capfont, fill=(150, 190, 220))
    sheet.save(os.path.join(OUT, "deepkit_all_menus.png"))

    with open(os.path.join(OUT, "deepkit_all_menus.txt"), "w", encoding="utf-8") as f:
        f.write("DeepKit screenshot catalog\n\n")
        for name, title, labels in index:
            f.write(f"{name} - {title}\n")
            for label in labels:
                f.write(f"  - {label}\n")
            f.write("\n")

    print(f"wrote {len(saved) + 2} files to {OUT}")
    print(f"contact sheet: deepkit_all_menus.png ({len(saved)} screens)")


if __name__ == "__main__":
    main()
