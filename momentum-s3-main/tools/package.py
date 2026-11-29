#!/usr/bin/env python3
"""Build the release zip (source + prebuilt 8 MB image + screenshots + flasher)."""
import hashlib
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "..", "DeepKit-M5StickS3-8MB.zip")
SKIP_DIRS = {"__pycache__", ".pytest_cache", "build"}
SKIP_EXT = {".pyc", ".map", ".elf"}


def main():
    bin_path = os.path.join(ROOT, "dist", "DeepKit-M5StickS3-8MB.bin")
    if not os.path.exists(bin_path):
        sys.exit("missing %s - build the firmware first" % bin_path)
    if os.path.getsize(bin_path) != 8 * 1024 * 1024:
        sys.exit("merged image is not exactly 8 MB: %d" % os.path.getsize(bin_path))

    files = []
    for base, dirs, names in os.walk(ROOT):
        rel = os.path.relpath(base, ROOT).replace("\\", "/")
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (rel == "dist" and d == "build")]
        for n in names:
            if os.path.splitext(n)[1] in SKIP_EXT:
                continue
            p = os.path.join(base, n)
            rp = os.path.join("momentum-s3-main", os.path.relpath(p, ROOT)).replace("\\", "/")
            files.append((p, rp))
    files.sort(key=lambda x: x[1])

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p, rp in files:
            z.write(p, rp)

    md5 = hashlib.md5(open(bin_path, "rb").read()).hexdigest()
    print("zip   %s" % OUT)
    print("size  %.2f MB" % (os.path.getsize(OUT) / 1048576.0))
    print("files %d" % len(files))
    print("bin   %d bytes  md5 %s" % (os.path.getsize(bin_path), md5))


if __name__ == "__main__":
    main()
