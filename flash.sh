#!/usr/bin/env bash
# DeepKit flasher for Linux/macOS.
# Usage: ./flash.sh [port] [full|lite]    (default: /dev/ttyACM0 lite)
set -euo pipefail

PORT="${1:-/dev/ttyACM0}"
MODE="${2:-lite}"
case "$MODE" in
    full) FW="DeepKit-M5StickS3-8MB.bin" ;;
    lite|*) FW="DeepKit-M5StickS3-8MB-lite.bin" ;;
esac
URL="https://raw.githubusercontent.com/flepo-hack/DeepKit/deepkit-custom-firmware/$FW"

if [ ! -f "$FW" ]; then
    echo "Downloading $FW ..."
    curl -L --fail -o "$FW" "$URL"
fi

python3 -m pip install --upgrade --quiet esptool
python3 -m esptool --chip esp32s3 --port "$PORT" --baud 921600 \
    write-flash 0x0 "$FW"

echo "Done. Unplug the stick and press the power button."
