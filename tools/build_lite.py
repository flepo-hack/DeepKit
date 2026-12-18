#!/usr/bin/env python3
"""Build, package and optionally flash DeepKit images.

Cross-platform core used by build-lite.bat. It finds PlatformIO, builds the
requested environment (lite by default, full or both with --mode), copies the
merged image to the release file name, checks the ESP32-S3 header, and updates
SHA256SUMS.

    python3 tools/build_lite.py                 # build + package lite
    python3 tools/build_lite.py --mode both     # lite and full
    python3 tools/build_lite.py --no-build --check
    python3 tools/build_lite.py --flash --port COM7
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import flash as _flash  # noqa: E402

MODES = {
    "lite": {"env": "m5stack-sticks3-lite", "name": "DeepKit-M5StickS3-8MB-lite.bin"},
    "full": {"env": "m5stack-sticks3", "name": "DeepKit-M5StickS3-8MB.bin"},
}
ENV = MODES["lite"]["env"]
NAME = MODES["lite"]["name"]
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


def build(pio, env_name):
    result = run(pio + ["run", "-e", env_name])
    if result.returncode != 0:
        raise SystemExit("PlatformIO build failed (exit %d)" % result.returncode)


def merged_path(env_name):
    return os.path.join(ROOT, "Bruce-%s.bin" % env_name)


def factory_path(env_name):
    return os.path.join(ROOT, ".pio", "build", env_name, "firmware.factory.bin")


def pick_source(env_name, build_started, require_fresh):
    """Return the image produced by this build; never silently ship a stale one."""
    candidates = [merged_path(env_name), factory_path(env_name)]
    fresh = [p for p in candidates if os.path.exists(p) and os.path.getsize(p) >= MIN_SIZE
             and os.path.getmtime(p) + 5 >= build_started]
    if fresh:
        return fresh[0]
    if not require_fresh:
        existing = [p for p in candidates if os.path.exists(p) and os.path.getsize(p) >= MIN_SIZE]
        if existing:
            return existing[0]
    raise SystemExit(
        "No fresh image for %s found. Run without --no-build, or rebuild that environment." % env_name
    )


def sha256(path):
    return _flash.sha256(path)


def verify(path):
    size = os.path.getsize(path)
    if size < MIN_SIZE:
        raise SystemExit("%s is too small (%d bytes)" % (os.path.basename(path), size))
    with open(path, "rb") as f:
        if f.read(1) != b"\xE9":
            raise SystemExit("%s does not start with the ESP32-S3 magic byte 0xE9" % os.path.basename(path))
    return size


def update_sums(name, digest, sums_path=None):
    sums_path = sums_path or SUMS
    lines = []
    if os.path.exists(sums_path):
        with open(sums_path, "r", encoding="utf-8") as f:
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
    tmp = sums_path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    os.replace(tmp, sums_path)


def package_mode(mode, build_started, no_build):
    info = MODES[mode]
    env_name, name = info["env"], info["name"]
    source = pick_source(env_name, build_started, require_fresh=not no_build)
    dest = os.path.join(ROOT, name)
    shutil.copyfile(source, dest)
    size = verify(dest)
    digest = sha256(dest)
    update_sums(name, digest)
    print("")
    print("%s image: %s" % (mode.capitalize(), name))
    print("Size:       %d bytes" % size)
    print("SHA256:     %s" % digest)
    print("SHA256SUMS: updated")
    return digest


def main():
    ap = argparse.ArgumentParser(description="Build the DeepKit firmware")
    ap.add_argument("--mode", choices=["lite", "full", "both"], default="lite")
    ap.add_argument("--no-build", action="store_true", help="package the existing build")
    ap.add_argument("--flash", action="store_true", help="flash after packaging")
    ap.add_argument("--check", action="store_true", help="verify the packaged image")
    ap.add_argument("--port", help="serial port for --flash")
    ap.add_argument("--baud", type=int, default=921600, help="flash baud (default 921600)")
    ap.add_argument("--install-pio", action="store_true", help="install PlatformIO if missing")
    args = ap.parse_args()

    started = time.time()
    modes = ["lite", "full"] if args.mode == "both" else [args.mode]
    if args.flash and len(modes) > 1:
        print("error: --flash needs a single --mode (lite or full), not both", file=sys.stderr)
        return 2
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
        for mode in modes:
            build(pio, MODES[mode]["env"])

    for mode in modes:
        package_mode(mode, started, args.no_build)

    if args.check:
        for mode in modes:
            check_cmd = [sys.executable, os.path.join(ROOT, "flash.py"), "--check", "--mode", mode]
            if run(check_cmd).returncode != 0:
                return 1
    if args.flash:
        mode = modes[-1]
        flash_cmd = [sys.executable, os.path.join(ROOT, "flash.py"), "--mode", mode, "--baud", str(args.baud)]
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
