#!/usr/bin/env bash
# DeepKit flasher for Linux/macOS.
# Usage: ./flash.sh [port] [full|lite]   (default: auto port, lite)
set -euo pipefail
PORT="${1:-}"
MODE="${2:-lite}"
ARGS=()
[ -n "$PORT" ] && ARGS+=(--port "$PORT")
ARGS+=(--mode "$MODE")
exec python3 "$(dirname "$0")/flash.py" "${ARGS[@]}"
