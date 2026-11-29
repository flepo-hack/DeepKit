#!/usr/bin/env bash
# Compile and run the pure-logic host tests with AddressSanitizer + UBSan.
set -euo pipefail
cd "$(dirname "$0")/.."

CXX="${CXX:-g++}"
OUT="${TMPDIR:-/tmp}/deepkit_host_test"

"$CXX" -std=c++17 -O1 -g -Wall -Wextra -Werror \
  -fsanitize=address,undefined -fno-omit-frame-pointer \
  -o "$OUT" tools/test_host.cpp

"$OUT"
