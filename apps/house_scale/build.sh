#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh ../faces/build.sh
"${CXX:-c++}" -std=c++20 -O3 -Wall -Wextra -Wpedantic -shared -fPIC kernel.cpp -o libhouse.so
