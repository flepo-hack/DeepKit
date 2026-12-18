#!/usr/bin/env python3
"""Verify the Epson NECext table and the NECext bit packing.

Core codes are checked against the Flipper-IRDB Epson EB-695Wi profile.
The discrete Power Off code is checked against a real raw capture,
Epson_projector_Power_Only.ir (83 55 / 91 6E).
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src", "modules", "ir", "epson_ir.cpp")

# First frame of Epson_projector_Power_Only.ir: 83 55, 91 6E.
RAW_POWER_OFF = "11000001101010101000100101110110"

CORE = {
    "Power (toggle)": "90 6F",
    "Power Off": "91 6E",
    "Freeze": "92 6D",
    "A/V Mute": "93 6C",
    "Source Search": "8C 73",
    "Video / HDMI": "70 8F",
    "USB": "76 89",
    "Computer": "94 6B",
    "LAN / Screen Mirror": "74 8B",
    "Menu": "9A 65",
    "Esc": "84 7B",
    "Enter": "85 7A",
    "Volume Up": "98 67",
    "Volume Down": "99 66",
    "Home / Help": "95 6A",
    "User": "9F 60",
}


def rev16(value):
    return int(f"{value:016b}"[::-1], 2)


def nec_ext_data(address, command):
    a = int(address.replace(" ", ""), 16)
    c = int(command.replace(" ", ""), 16)
    new_address = ((a >> 8) | (a << 8)) & 0xFFFF
    new_command = ((c >> 8) | (c << 8)) & 0xFFFF
    return (rev16(new_address) << 16) | rev16(new_command)


def main():
    src = open(SRC, encoding="utf-8").read()
    codes = dict(re.findall(r'\{"([^"]+)",\s*"([0-9A-Fa-f]{2} [0-9A-Fa-f]{2})"\}', src))

    for label, code in CORE.items():
        assert codes.get(label) == code, (label, codes.get(label), code)

    for label, code in codes.items():
        first, second = code.split()
        assert int(first, 16) ^ int(second, 16) == 0xFF, (label, code)

    assert 'const char *EPSON_ADDR = "83 55";' in src
    assert 'const char *EPSON_ALT = "81 03";' in src
    assert 'const char *EPSON_ALT_POWER = "F0 0F";' in src
    assert codes.get("D4 / SCART") == "7E 81"
    assert "Gamma" not in codes

    # The C++ sender byte-swaps and bit-reverses both words before sendNEC().
    # This is the exact 32-bit payload of a real Epson power-off capture.
    assert f"{nec_ext_data('83 55', '91 6E'):032b}" == RAW_POWER_OFF

    # Shutdown must send only the verified discrete off on 83 55, never a
    # toggle and never the unconfirmed 81 03 address.
    body = re.search(r"void shutdownAll\(\) \{(.*?)\n\}", src, re.S).group(1)
    body = re.sub(r"//.*", "", body)  # comments may explain why a toggle is not used
    assert body.count('sendCode(EPSON_ADDR, "91 6E")') == 2
    assert "90 6F" not in body
    assert "F0 0F" not in body
    assert "EPSON_ALT" not in body
    assert '"Shutdown (discrete off)"' in src
    assert "Shutdown (all codes)" not in src

    # 81 03 uses its confirmed F0 0F power code, not the 83 55 table.
    assert '"Power toggle (81 03)"' in src
    assert "sendCode(EPSON_ALT, EPSON_ALT_POWER)" in src
    assert '"Power Off (81 03)"' not in src
    assert '"Full remote (81 03)"' not in src

    print(
        "ok: %d Epson codes, inverse pairs, EB-695Wi core, "
        "raw Power Off bit match, safe shutdown, 81 03 uses F0 0F" % len(codes)
    )
    assert len(codes) == 34, len(codes)


if __name__ == "__main__":
    main()
