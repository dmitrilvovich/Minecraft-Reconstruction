#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh ../house_scale/build.sh
"${CXX:-c++}" -std=c++20 -O3 -Wall -Wextra -Wpedantic -fPIC -shared checker.cpp -o checker.so
