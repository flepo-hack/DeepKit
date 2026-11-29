#!/usr/bin/env bash
# Full DeepKit verification:
#   1. regenerate mascot + logo assets
#   2. decode the real C assets and render screenshots
#   3. host unit tests (ASan + UBSan)
#   4. firmware build (when arduino-cli is available)
#   5. package the release zip
#   6. source, asset, flasher and package tests
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== 1/6 regenerate mascot + boot + logo assets =="
python3 tools/gen_cat.py
python3 tools/gen_boot.py

echo "== 2/6 decode real C assets and render screenshots =="
python3 tools/sim.py

echo "== 3/6 host unit tests (ASan + UBSan) =="
bash tools/test_host.sh

echo "== 4/6 firmware build (warnings are fatal for DeepKit sources) =="
if command -v arduino-cli >/dev/null 2>&1; then
  rm -rf dist/build
  arduino-cli compile \
    --fqbn "esp32:esp32:esp32s3:FlashSize=8M,PSRAM=enabled,PartitionScheme=default_8MB,USBMode=default,CDCOnBoot=default" \
    --build-property upload.maximum_size=6291456 --warnings all \
    --output-dir dist/build firmware/MomentumS3 | tee /tmp/deepkit-build.log
  if grep -E "MomentumS3/.*warning:" /tmp/deepkit-build.log; then
    echo "DeepKit sources produced warnings" >&2
    exit 1
  fi
  cp dist/build/MomentumS3.ino.merged.bin dist/DeepKit-M5StickS3-8MB.bin
  cp dist/build/MomentumS3.ino.bin dist/DeepKit-M5StickS3-app.bin
  echo "refreshed dist/DeepKit-M5StickS3-8MB.bin"
else
  echo "arduino-cli not found - skipping compile (assets/tests still verified)"
fi

echo "== 5/6 package release zip =="
python3 tools/package.py

echo "== 6/6 source, asset, flasher and package tests =="
python3 tools/test_logic.py
