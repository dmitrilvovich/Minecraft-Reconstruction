#!/bin/sh
# Compile the actual search library, locked kernel and exhaustive checks; no DOM or input files.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
emcmake cmake -S "$root" -B "$tmp" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DMCR_BUILD_RECONSTRUCT=OFF -DMCR_ENABLE_PYTHON_ORACLE=OFF \
  '-DCMAKE_EXE_LINKER_FLAGS=-sSINGLE_FILE=1 -sENVIRONMENT=node -sFILESYSTEM=0'
cmake --build "$tmp" --target house_search_tests house_factor_tests --parallel 2
node "$tmp/house_search_tests.js"
node "$tmp/house_factor_tests.js"
