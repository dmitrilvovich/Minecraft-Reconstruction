#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh ../doorway/build.sh
"${CXX:-c++}" -O2 -std=c++20 -Wall -Wextra -Wpedantic -shared -fPIC filter.cpp -o libfaces.so
