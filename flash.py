#!/usr/bin/env python3
"""DeepKit universal flasher.

One command, any OS, no Arduino IDE:

    python3 flash.py                 # interactive full/lite choice
    python3 flash.py --mode lite     # bare StickS3
    python3 flash.py --port COM7     # pick a port
    python3 flash.py --file my.bin   # flash a local image
    python3 flash.py --check         # verify a local image only

The script downloads the image from the repository when it is not present,
checks its size and SHA256 (the release SHA256SUMS is preferred for downloads,
the local SHA256SUMS for local files), installs esptool if needed, auto-detects
the USB-C port and verifies the flash afterwards.

Android/Termux: install python + pyserial, connect a USB-C OTG cable, allow
USB access for Termux and run `python flash.py --port /dev/ttyACM0`.
"""
import argparse
import glob
import hashlib
import os
import platform
import re
import subprocess
import sys
import urllib.request

BASE = "https://github.com/flepo-hack/DeepKit/releases/latest/download"
FILES = {
    "full": "DeepKit-M5StickS3-8MB.bin",
    "lite": "DeepKit-M5StickS3-8MB-lite.bin",
}
MIN_SIZE = 3_000_000
BAUD = 921600


def say(msg):
    print(msg, flush=True)


def pip_install(pkg):
    say("Installing %s ..." % pkg)
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", pkg])


def ensure_esptool():
    try:
        import esptool  # noqa: F401
    except ImportError:
        pip_install("esptool")
        import esptool  # noqa: F401
    return [sys.executable, "-m", "esptool"]


def esptool_version(esptool):
    try:
        out = subprocess.run(esptool + ["version"], capture_output=True, text=True, timeout=30).stdout
    except Exception:
        out = ""
    m = re.search(r"v?(\d+)\.", out)
    return int(m.group(1)) if m else 5


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest):
    say("Downloading %s ..." % url)
    tmp = dest + ".part"
    total = 0
    try:
        with urllib.request.urlopen(url, timeout=60) as r, open(tmp, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            done = 0
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if total:
                    sys.stdout.write("\r  %d%%" % (done * 100 // total))
                    sys.stdout.flush()
        if total:
            sys.stdout.write("\n")
        if total and os.path.getsize(tmp) != total:
            raise SystemExit("Download incomplete: got %d of %d bytes." % (os.path.getsize(tmp), total))
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def parse_sums(text, name):
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == name:
            return parts[0].lower()
    return None


def read_sums_file(path):
    sums = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if len(parts) == 2:
                sums[parts[1].lstrip("*")] = parts[0].lower()
    return sums


def expected_sha(name, remote_first=False, allow_remote=True):
    """Return the expected SHA256 for `name`.

    Downloaded release images are checked against the release SHA256SUMS first
    (the local file can be older than the latest release). Local files are
    checked against the repository SHA256SUMS first; pass allow_remote=False
    for a local custom file so a missing entry does not wait on the network.
    """
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "SHA256SUMS")
    remote = BASE + "/SHA256SUMS"
    if not allow_remote:
        sources = [local]
    else:
        sources = [remote, local] if remote_first else [local, remote]
    for source in sources:
        try:
            if source.startswith("http"):
                with urllib.request.urlopen(source, timeout=20) as r:
                    text = r.read().decode("utf-8", "replace")
            else:
                with open(source, "r", encoding="utf-8") as f:
                    text = f.read()
            digest = parse_sums(text, name)
            if digest:
                return digest
        except Exception:
            continue
    return None


def serial_ports():
    try:
        from serial.tools import list_ports
        ports = [p.device for p in list_ports.comports()]
    except Exception:
        ports = []
    if not ports:
        if platform.system() == "Windows":
            ports = ["COM%d" % i for i in range(1, 40)]
        else:
            ports = glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*")
            ports += glob.glob("/dev/cu.usbmodem*") + glob.glob("/dev/cu.usbserial*")
    return sorted(set(ports))


def pick_port(given):
    if given:
        return given
    ports = serial_ports()
    if len(ports) == 1:
        say("Found port: %s" % ports[0])
        return ports[0]
    if not ports:
        say("No serial port found. Plug the stick in with a USB-C *data* cable.")
        say("Hold the power button while plugging in if it does not appear.")
        port = input("Port (for example COM3 or /dev/ttyACM0): ").strip()
        if not port:
            raise SystemExit("No port selected.")
        return port
    say("Ports:")
    for i, p in enumerate(ports, 1):
        say("  %d) %s" % (i, p))
    while True:
        try:
            n = int(input("Choose 1-%d: " % len(ports)))
            if 1 <= n <= len(ports):
                return ports[n - 1]
        except ValueError:
            pass
        except EOFError:
            raise SystemExit("No port selected.")


def resolve_image(args):
    if args.file:
        path = args.file
        if path.startswith("http://") or path.startswith("https://"):
            name = os.path.basename(path.split("?")[0])
            path = name
            if not os.path.exists(path):
                download(args.file, path)
            return path, expected_sha(name, remote_first=True)
        if not os.path.exists(path):
            raise SystemExit("File not found: %s" % path)
        return path, expected_sha(os.path.basename(path), allow_remote=False)

    mode = args.mode
    if mode == "ask" and args.check:
        mode = "lite"
        say("Checking the lite image (use --mode full to check the full image).")
    elif mode == "ask":
        say("Select the firmware:")
        say("  1) Full - every module (RF, NRF24, LoRa, FM, GPS, RFID, Ethernet)")
        say("  2) Lite - bare StickS3, module menus removed (recommended)")
        try:
            choice = input("Choose [1/2] (default 2): ").strip()
        except EOFError:
            choice = ""
        mode = "full" if choice == "1" else "lite"
    name = FILES[mode]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
    if not os.path.exists(path):
        download(BASE + "/" + name, path)
        return path, expected_sha(name, remote_first=True)
    return path, expected_sha(name)


def verify_image(path, want_sha):
    size = os.path.getsize(path)
    if size < MIN_SIZE:
        raise SystemExit("Firmware looks too small (%d bytes). Download it again." % size)
    got = sha256(path)
    say("Image: %s" % os.path.basename(path))
    say("Size : %d bytes" % size)
    say("SHA256: %s" % got)
    if want_sha and got != want_sha:
        raise SystemExit("SHA256 mismatch!\n  expected %s\n  got      %s" % (want_sha, got))
    if want_sha:
        say("SHA256 matches SHA256SUMS")
    else:
        say("SHA256 not checked (no SHA256SUMS entry for this file)")


def main():
    ap = argparse.ArgumentParser(description="Flash DeepKit on an M5StickS3 (ESP32-S3, 8 MB).")
    ap.add_argument("--mode", choices=["full", "lite", "ask"], default="ask")
    ap.add_argument("--file", help="local .bin or URL to flash instead of the release image")
    ap.add_argument("--port", help="serial port (auto-detected when omitted)")
    ap.add_argument("--baud", type=int, default=BAUD)
    ap.add_argument("--erase", action="store_true", help="erase the whole flash first")
    ap.add_argument("--no-verify", action="store_true", help="skip the post-flash verify")
    ap.add_argument("--check", action="store_true", help="verify the image only, do not flash")
    args = ap.parse_args()

    path, want_sha = resolve_image(args)
    verify_image(path, want_sha)
    if args.check:
        return

    esptool = ensure_esptool()
    major = esptool_version(esptool)
    cmd_write = "write-flash" if major >= 5 else "write_flash"
    cmd_verify = "verify-flash" if major >= 5 else "verify_flash"
    cmd_erase = "erase-flash" if major >= 5 else "erase_flash"
    port = pick_port(args.port)

    base = esptool + ["--chip", "esp32s3", "--port", port, "--baud", str(args.baud)]
    say("\nFlashing %s to %s ..." % (os.path.basename(path), port))
    if args.erase:
        subprocess.check_call(base + [cmd_erase])
    subprocess.check_call(base + [cmd_write, "0x0", path])

    if not args.no_verify:
        say("\nVerifying ...")
        subprocess.check_call(base + [cmd_verify, "0x0", path])

    say("\nDone. Unplug the stick and press the power button.")
    say("First boot takes ~5 s. M5 opens the category rail on the home screen.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        say("\nCancelled.")
        sys.exit(130)
