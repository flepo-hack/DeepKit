#!/usr/bin/env bash
# DeepKit flasher for Linux/macOS.
# Usage: ./flash.sh [port] [full|lite] [more flash.py options]
# Default: auto port, lite.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
ARGS=()
if [ $# -gt 0 ] && [ "${1#-}" = "$1" ]; then
  ARGS+=(--port "$1")
  shift
fi
if [ $# -gt 0 ] && { [ "$1" = "full" ] || [ "$1" = "lite" ]; }; then
  ARGS+=(--mode "$1")
  shift
fi
case " $* " in
  *" --mode "*) ;;
  *) ARGS+=(--mode lite) ;;
esac
ARGS+=("$@")
exec python3 "$DIR/flash.py" "${ARGS[@]}"
