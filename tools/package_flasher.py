#!/usr/bin/env python3
"""Package the Windows flasher zip for a release.

Checks both images against SHA256SUMS, then writes
dist/DeepKit-Flasher-v<version>.zip with the images, batch wrappers, flash.py,
SHA256SUMS and FLASHING.md.

Usage:
    python3 tools/package_flasher.py                 # uses VERSION
    python3 tools/package_flasher.py --version 5.10.0 --check-only
"""
import argparse
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import flash as _flash  # noqa: E402

IMAGES = ["DeepKit-M5StickS3-8MB.bin", "DeepKit-M5StickS3-8MB-lite.bin"]
WINDOWS = ["installer.bat", "flasher-lite.bat", "flasher-full.bat"]
EXTRA = ["flash.py", "SHA256SUMS", "FLASHING.md"]
VERSION = "5.10.0"


def sha256(path):
    return _flash.sha256(path)


def read_sums(root):
    return _flash.read_sums_file(os.path.join(root, "SHA256SUMS"))


def verify_images(root=ROOT):
    sums = read_sums(root)
    missing = []
    for name in IMAGES:
        path = os.path.join(root, name)
        if not os.path.exists(path):
            raise SystemExit("Missing image: " + name)
        if name not in sums:
            raise SystemExit("SHA256SUMS has no line for " + name)
        got = sha256(path)
        if got != sums[name]:
            raise SystemExit("SHA256 mismatch for %s.\n  expected %s\n  got      %s" % (name, sums[name], got))
    for name in WINDOWS + EXTRA:
        if not os.path.exists(os.path.join(root, name)):
            missing.append(name)
    if missing:
        raise SystemExit("Missing release files: " + ", ".join(missing))
    return sums


def build_zip(version, out_dir=None, root=ROOT):
    verify_images(root)
    out_dir = out_dir or os.path.join(root, "dist")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "DeepKit-Flasher-v%s.zip" % version)
    names = IMAGES + WINDOWS + EXTRA
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for name in names:
            zf.write(os.path.join(root, name), arcname=name)
    return out_path, names


def main():
    ap = argparse.ArgumentParser(description="Package the DeepKit Windows flasher zip")
    ap.add_argument("--version", default=VERSION, help="release version (default: %s)" % VERSION)
    ap.add_argument("--out", help="output directory (default: dist/)")
    ap.add_argument("--check-only", action="store_true", help="only verify images and SHA256SUMS")
    args = ap.parse_args()

    sums = verify_images()
    print("Images match SHA256SUMS:")
    for name in IMAGES:
        print("  %s  %s" % (sums[name][:16] + "...", name))
    if args.check_only:
        return 0
    out_path, names = build_zip(args.version, args.out)
    print("Wrote %s (%d files, %d bytes)" % (out_path, len(names), os.path.getsize(out_path)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
