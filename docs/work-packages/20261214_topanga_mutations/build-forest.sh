#!/usr/bin/env bash
set -eu
pkg=$(cd "$(dirname "$0")" && pwd)
export PATH=/usr/bin:/bin:$PATH
export FC=/usr/bin/gfortran
cd "$1/src"
make clean
make -j8 wepp_hill
cp wepp_hill ../plain
patch --fuzz=0 -p1 < "$pkg/observer.patch"
make -j8 wepp_hill
cp wepp_hill ../observer
