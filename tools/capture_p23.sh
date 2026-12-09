#!/usr/bin/env bash
set -euo pipefail
forest=$(realpath "${1:?provide the Forest repository}")
scratch=$(realpath -m "${2:?provide a new scratch directory}")
probes=$(realpath "$(dirname "$0")/p23-probes.patch")
mkdir "$scratch"
cd "$scratch"
pin=b96bfced25b7388e930100693f5549df93375a99
fixture=tests/fixtures/delicate_game_pw0
git -C "$forest" archive "$pin" src fpm-src "$fixture/runs" release/wepp_261207_hill | tar x
patch -p1 < "$probes"
make -C src -j4 wepp_hill >build.log
cd "$fixture/runs"
mkdir -p ../output
touch wepp_observe.on
for binary in release/wepp_261207_hill src/wepp_hill; do
    name=${binary##*/}
    "$scratch/$binary" <p23.run >"$scratch/$name.log"
    grep -q 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' "$scratch/$name.log"
    awk '$1==1 && $2==94 && $3==1' ../output/H23.wat.dat >"$scratch/$name.row"
    test -s "$scratch/$name.row"
done
cd "$scratch"
diff wepp_261207_hill.row wepp_hill.row
awk '$1=="ROW"{print $2","$3","$4","$5}' wepp_hill.log
cat wepp_hill.row
