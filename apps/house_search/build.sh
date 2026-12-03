#!/bin/sh
# Standalone native CLI, with no Python, CMake, dlopen or shared-kernel prerequisite.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
exec "${CXX:-c++}" -std=c++23 -O2 -Wall -Wextra -Wpedantic -I"$root/include" -isystem "$root/third_party/picojson" \
    "$root/src/house/image_factors.cpp" "$root/src/house/problem.cpp" "$root/src/house/search.cpp" "$root/apps/house_scale/kernel.cpp" \
    "$root/apps/house_search/image_input.cpp" "$root/apps/house_search/run_io.cpp" "$root/apps/house_search/main.cpp" -o "${1:-mcr_house_search}"
