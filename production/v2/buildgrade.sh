#!/bin/sh
set -eu
cd "$(dirname "$0")"
if command -v pkg-config >/dev/null && pkg-config --exists libturbojpeg; then
    # pkg-config returns separate compiler and linker flags.
    "${CXX:-c++}" -O3 -ffast-math -std=c++17 grade.cpp $(pkg-config --cflags --libs libturbojpeg) -o grade
elif command -v brew >/dev/null; then
    prefix=$(brew --prefix jpeg-turbo)
    "${CXX:-c++}" -O3 -ffast-math -std=c++17 -I"$prefix/include" -L"$prefix/lib" grade.cpp -lturbojpeg -o grade
else
    "${CXX:-c++}" -O3 -ffast-math -std=c++17 grade.cpp -lturbojpeg -o grade
fi
