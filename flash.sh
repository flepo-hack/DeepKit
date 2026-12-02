#!/usr/bin/env bash
# DeepKit flasher for Linux/macOS.
# Usage: ./flash.sh [port]     (default: /dev/ttyACM0)
set -euo pipefail

FW="DeepKit-M5StickS3-8MB.bin"
URL="https://raw.githubusercontent.com/flepo-hack/DeepKit/deepkit-custom-firmware/DeepKit-M5StickS3-8MB.bin"
PORT="${1:-/dev/ttyACM0}"

if [ ! -f "$FW" ]; then
    echo "Downloading $FW ..."
    curl -L --fail -o "$FW" "$URL"
fi

python3 -m pip install --upgrade --quiet esptool
python3 -m esptool --chip esp32s3 --port "$PORT" --baud 921600 \
    write-flash 0x0 "$FW"

echo "Done. Unplug the stick and press the power button."
