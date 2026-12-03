#!/bin/sh
# Compile the actual search library, locked kernel and exhaustive checks; no DOM or input files.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
emcmake cmake -S "$root" -B "$tmp" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DMCR_HOUSE_TEST_EMBED="${MCR_HOUSE_TEST_EMBED:-}" -DMCR_BUILD_RECONSTRUCT=OFF -DMCR_ENABLE_PYTHON_ORACLE=OFF \
  '-DCMAKE_EXE_LINKER_FLAGS=-sSINGLE_FILE=1 -sENVIRONMENT=node -sFILESYSTEM=0 -sALLOW_MEMORY_GROWTH=1'
cmake --build "$tmp" --target house_search_tests house_factor_tests house_render_tests house_pipeline_tests --parallel 2
node "$tmp/house_search_tests.js"
node "$tmp/house_factor_tests.js"
node "$tmp/house_render_tests.js"
node "$tmp/house_pipeline_tests.js"
if [ -n "${MCR_HOUSE_TEST_EMBED:-}" ]; then
  cmake --build "$tmp" --target house_render_portable --parallel 2
  node "$tmp/house_render_portable.js"
fi
