#!/usr/bin/env python3
"""Verify that the lite image only advertises hardware the stock StickS3 has.

Run after packaging both images:
    /usr/local/bin/python3 tools/test_lite_scope.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL = os.path.join(ROOT, "DeepKit-M5StickS3-8MB.bin")
LITE = os.path.join(ROOT, "DeepKit-M5StickS3-8MB-lite.bin")
BOARD_INI = os.path.join(ROOT, "boards", "m5stack-sticks3", "m5stack-sticks3.ini")

# UI strings that only make sense with an external RF, NRF24, LoRa, FM, GPS,
# RFID or Ethernet module. They must survive in the full build and disappear
# from the bare-StickS3 lite build.
REMOVED_IN_LITE = (
    "Wardriving",
    "Scan Hosts",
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

    print(
        "ok: lite %d B (-%d), %d unsupported labels removed, source filter active"
        % (len(lite), len(full) - len(lite), len(REMOVED_IN_LITE))
    )


if __name__ == "__main__":
    main()
