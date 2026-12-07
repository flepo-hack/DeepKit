#!/usr/bin/env python3
"""Build, package and optionally flash the DeepKit lite image.

This is the cross-platform core used by build-lite.bat. It finds PlatformIO,
builds the m5stack-sticks3-lite environment, copies the merged image to
DeepKit-M5StickS3-8MB-lite.bin, checks the ESP32-S3 header, and updates the
lite line in SHA256SUMS.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = "m5stack-sticks3-lite"
NAME = "DeepKit-M5StickS3-8MB-lite.bin"
MERGED = os.path.join(ROOT, "Bruce-m5stack-sticks3-lite.bin")
FACTORY = os.path.join(ROOT, ".pio", "build", ENV, "firmware.factory.bin")
SUMS = os.path.join(ROOT, "SHA256SUMS")
MIN_SIZE = 4_000_000
MISSING_PIO = 3


def run(cmd, quiet=False):
    if not quiet:
        print("> " + " ".join(cmd))
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=quiet)


def module_works(python):
    return run([python, "-c", "import platformio"], quiet=True).returncode == 0


def find_pio():
    env = os.environ.get("PIO")
    if env and (os.path.exists(env) or shutil.which(env)):
        return [env]
    for name in ("pio", "pio.exe", "platformio", "platformio.exe"):
        path = shutil.which(name)
        if path:
            return [path]
    home = os.path.expanduser("~")
    for path in (
        os.path.join(home, ".platformio", "penv", "Scripts", "pio.exe"),
        os.path.join(home, ".platformio", "penv", "Scripts", "platformio.exe"),
        os.path.join(home, ".platformio", "penv", "bin", "pio"),
    ):
        if os.path.exists(path):
            return [path]
    for python in (sys.executable, shutil.which("py"), shutil.which("python"), shutil.which("python3")):
        if python and module_works(python):
            return [python, "-m", "platformio"]
    return None


def install_pio():
    print("PlatformIO is not installed; installing it with pip ...")
    result = run([sys.executable, "-m", "pip", "install", "-U", "platformio"])
    if result.returncode != 0:
        raise SystemExit("pip install platformio failed")
    pio = find_pio()
    if not pio:
        raise SystemExit("PlatformIO was installed but is still not on PATH")
    return pio


def build(pio):
    result = run(pio + ["run", "-e", ENV])
    if result.returncode != 0:
        raise SystemExit("PlatformIO build failed (exit %d)" % result.returncode)


def pick_source(build_started):
    candidates = [MERGED, FACTORY]
    for path in candidates:
        if os.path.exists(path) and os.path.getsize(path) >= MIN_SIZE:
            # A stale merged image from an older build must not be shipped.
            if os.path.getmtime(path) + 5 >= build_started:
                return path
    for path in candidates:
        if os.path.exists(path) and os.path.getsize(path) >= MIN_SIZE:
            return path
    raise SystemExit("No built lite image found. Run without --no-build first.")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(path):
    size = os.path.getsize(path)
    if size < MIN_SIZE:
        raise SystemExit("Lite image is too small (%d bytes)" % size)
    with open(path, "rb") as f:
        if f.read(1) != b"\xE9":
            raise SystemExit("Lite image does not start with the ESP32-S3 magic byte 0xE9")
    return size


def update_sums(name, digest):
    lines = []
    if os.path.exists(SUMS):
        with open(SUMS, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
    out = []
    replaced = False
    for line in lines:
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == name:
            out.append("%s  %s" % (digest, name))
            replaced = True
        else:
            out.append(line)
    if not replaced:
        out.append("%s  %s" % (digest, name))
    tmp = SUMS + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    os.replace(tmp, SUMS)


def main():
    ap = argparse.ArgumentParser(description="Build the DeepKit lite firmware")
    ap.add_argument("--no-build", action="store_true", help="package the existing build")
    ap.add_argument("--flash", action="store_true", help="flash after packaging")
    ap.add_argument("--check", action="store_true", help="verify the packaged image")
    ap.add_argument("--port", help="serial port for --flash")
    ap.add_argument("--baud", type=int, default=921600, help="flash baud (default 921600)")
    ap.add_argument("--install-pio", action="store_true", help="install PlatformIO if missing")
    args = ap.parse_args()

    started = time.time()
    if not args.no_build:
        pio = find_pio()
        if not pio:
            if args.install_pio:
                pio = install_pio()
            else:
                print("PlatformIO was not found.", file=sys.stderr)
                print("Install it with:  py -3 -m pip install -U platformio", file=sys.stderr)
                print("or run this script with --install-pio.", file=sys.stderr)
                return MISSING_PIO
        build(pio)

    source = pick_source(started)
    dest = os.path.join(ROOT, NAME)
    shutil.copyfile(source, dest)
    size = verify(dest)
    digest = sha256(dest)
    update_sums(NAME, digest)

    print("")
    print("Lite image: %s" % NAME)
    print("Size:       %d bytes" % size)
    print("SHA256:     %s" % digest)
    print("SHA256SUMS: updated")

    if args.check:
        check_cmd = [sys.executable, os.path.join(ROOT, "flash.py"), "--check", "--mode", "lite"]
        if run(check_cmd).returncode != 0:
            return 1
    if args.flash:
        flash_cmd = [sys.executable, os.path.join(ROOT, "flash.py"), "--mode", "lite", "--baud", str(args.baud)]
        if args.port:
            flash_cmd += ["--port", args.port]
        return run(flash_cmd).returncode
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:
        print("error: %s" % exc, file=sys.stderr)
        sys.exit(1)
