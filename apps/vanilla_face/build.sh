#!/bin/sh
set -eu
cd "$(dirname "$0")"
c++ -std=c++20 -O2 -I../../include project.cpp ../../src/math/rational.cpp ../../src/geometry/aabb.cpp ../../src/camera/pinhole.cpp -o project
