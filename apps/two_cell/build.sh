#!/bin/sh
set -eu
cd "$(dirname "$0")"
"${CXX:-c++}" -std=c++20 -O2 -Wall -Wextra -Wpedantic -fPIC -shared -I../../include \
  native.cpp ../../src/math/rational.cpp ../../src/geometry/aabb.cpp ../../src/camera/pinhole.cpp \
  -o libtwo_cell.so
