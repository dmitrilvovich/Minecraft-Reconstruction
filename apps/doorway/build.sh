#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh ../four_cell/build.sh
"${CXX:-c++}" -std=c++20 -O2 -Wall -Wextra -Wpedantic -fPIC -shared search.cpp -o libdoorway.so
