#!/usr/bin/env bash
set -euo pipefail
d=$(realpath "$(dirname "$0")")
w=$(realpath "${1:?D2 scratch directory}")
mkdir "$w/native"
git -C ../wepp-forest archive 86924d1f7728f2d5676e8e0584d0e38326ce1508 src |
    tar -x -C "$w/native"
cd "$w/native/src"
cp includes_hill/*.inc .
/usr/bin/gfortran -I. -cpp -O2 -fcheck=all -fno-align-commons -ffixed-line-length-72 \
    -finit-local-zero -ffpe-trap=invalid,zero,overflow "$d/native.for" \
    purk.for perc.for wepp_observe.for -o probe
./probe >"$w/native.csv"
