#!/usr/bin/env python3
"""Verify that the lite image only advertises hardware the stock StickS3 has.

Also guards the minimum feature set that must be in *both* images: the WiFi
network tools, BLE, IR, Scripts (JavaScript) and BadUSB menus all work on
the bare StickS3, so the lite build must not drop them again.

Run after packaging both images:
    /usr/local/bin/python3 tools/test_lite_scope.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL = os.path.join(ROOT, "DeepKit-M5StickS3-8MB.bin")
LITE = os.path.join(ROOT, "DeepKit-M5StickS3-8MB-lite.bin")
BOARD_INI = os.path.join(ROOT, "boards", "m5stack-sticks3", "m5stack-sticks3.ini")

# UI strings that only make sense with an external RF, NRF24, LoRa, FM, GPS
# or RFID module (or Ethernet). They must survive in the full build and
# disappear from the bare-StickS3 lite build. Host scanning used to sit here
# too, but it runs over the built-in WiFi, so it belongs to both images.
REMOVED_IN_LITE = (
    "Wardriving",
    "RF Module",
    "RF Frequency",
    "GPS Pins",
    "CC1101 Pins",
    "NRF24  Pins",
    "LoRa Pins",
    "ST25R3916 Pins",
    "W5500 Pins",
    "Custom SubGHz",
    "Subghz Tx",
    "Wigle Upload",
    "WDG Upload",
    "Jam & Connect",
)

# Menus and entry points for hardware the bare StickS3 really has. These
# must be in the lite image and the full image (menu label -> where it lives).
# WiFi: join/AP, TCP, Telnet, SSH, host scan, ARP, deauth, portal, beacon,
# analyzer, handshake capture, pass recovery, Web UI.
# BLE: scan, sniffer, spam, suite, Bad BLE, keyboard, media, presenter,
# iBeacon, Ninebot.
# IR: TV-B-Gone, Custom IR (.ir playback), Epson, IR Read, Jammer.
# Scripts/automation: interpreter, BadUSB, BLE keyboard, Ducky script path.
REQUIRED_IN_BOTH = (
    # WiFi network tools
    "Connect to Wifi",
    "Start WiFi AP",
    "Listen TCP",
    "TelNET",
    "SSH",
    "Scan Hosts",
    "ARP Poisoning",
    "Station Deauth",
    "Capture Handshake",
    "WiFi Pass Recovery",
    "Channel Analyzer",
    "Evil Portal",
    "Clone Portal",
    "Beacon SPAM",
    "Deauth Flood",
    "Enhanced Deauth",
    "Web UI (AP)",
    # BLE
    "BLE Scan",
    "BLE Sniffer",
    "BLE Spam",
    "BLE Suite",
    "Bad BLE",
    "BLE Keyboard",
    "Media Cmds",
    "Presenter mode",
    "iBeacon",
    "Ninebot",
    # IR
    "TV-B-Gone",
    "Custom IR",
    "Epson Projector",
    "IR Read",
    "IR Jammer",
    # Scripts and automation
    "Scripts",
    "BadUSB",
    "USB HID",
    "DuckyScript",
    "require",
)


def data(path):
    with open(path, "rb") as f:
        return f.read()


def main():
    for path in (FULL, LITE):
        if not os.path.exists(path):
            raise SystemExit("missing image: %s" % path)
        if data(path)[:1] != b"\xE9":
            raise SystemExit("%s is not an ESP32 image" % path)

    full = data(FULL)
    lite = data(LITE)
    for label in REMOVED_IN_LITE:
        needle = label.encode()
        assert needle in full, "full image lost %r" % label
        assert needle not in lite, "lite image still advertises %r" % label

    for label in REQUIRED_IN_BOTH:
        needle = label.encode()
        assert needle in full, "full image lost required feature %r" % label
        assert needle in lite, "lite image lost required feature %r" % label

    assert len(lite) < len(full) - 100_000, (len(full), len(lite))

    ini = open(BOARD_INI, encoding="utf-8").read()
    assert "-DDEEPKIT_NO_MODULES=1" in ini
    for excluded in (
        "core/menu_items/RFMenu.cpp",
        "core/menu_items/NRF24.cpp",
        "core/menu_items/LoRaMenu.cpp",
        "core/menu_items/FMMenu.cpp",
        "core/menu_items/GpsMenu.cpp",
        "core/menu_items/RFIDMenu.cpp",
        "core/menu_items/EthernetMenu.cpp",
        "core/serial_commands/rf_commands.cpp",
        "core/serial_commands/rfid_commands.cpp",
    ):
        assert "-<%s>" % excluded in ini, excluded

    wifi_menu = open(os.path.join(ROOT, "src/core/menu_items/WifiMenu.cpp"), encoding="utf-8").read()
    assert '#include "modules/ethernet/ARPScanner.h"' in wifi_menu
    assert wifi_menu.count("DEEPKIT_NO_MODULES") == 0, "WiFi tools must not be gated off in lite"
    wifi_cli = open(os.path.join(ROOT, "src/core/serial_commands/wifi_commands.cpp"), encoding="utf-8").read()
    assert 'addCommand("arp"' in wifi_cli
    assert wifi_cli.count("DEEPKIT_NO_MODULES") == 0, "arp CLI command must not be gated off in lite"

    print(
        "ok: lite %d B (-%d), %d external-module labels removed, %d required features in both images"
        % (len(lite), len(full) - len(lite), len(REMOVED_IN_LITE), len(REQUIRED_IN_BOTH))
    )


if __name__ == "__main__":
    main()
