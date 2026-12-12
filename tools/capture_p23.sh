#!/usr/bin/env bash
set -euo pipefail
forest=$(realpath "${1:?provide the Forest repository}")
scratch=$(realpath -m "${2:?provide a new scratch directory}")
probes=$(realpath "$(dirname "$0")/p23-probes.patch")
driver=$(realpath "$(dirname "$0")/../examples/p23-day94/reference.for")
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
# Replay the historical forcing and soil stocks through the corrected routines.
mkdir corrected
git -C "$forest" archive 0b04bc201b1acce79275578b85221b0d8c4f2a2d src | tar -x -C corrected
src=corrected/src
gfortran -O2 -std=legacy -fcheck=all -fno-align-commons -finit-local-zero \
    -mcmodel=medium -no-pie -I "$src" "$driver" \
    "$src"/{grna,newton,depsto,reid,qinf}.for -o corrected/reference
{
    awk '$1=="INPUT" { $1=""; print }' wepp_hill.log
    awk '$1=="LAYERS" { $1=""; print }' wepp_hill.log
    awk '$1=="ROUTE" {print $2,$3}' wepp_hill.log
    awk '$1=="FORCE" {print $2,$3,$4}' wepp_hill.log
} | corrected/reference >corrected/event.log
awk 'BEGIN {print "time_s,liquid_m,infiltration_m,excess_m"}
     $1=="ROW" {print $2","$3","$4","$5}' corrected/event.log >corrected/intervals.csv
awk 'BEGIN {print "storm_mm,wat_q_mm"}
     $1=="DAILY" {print $2","$3}' corrected/event.log >corrected/daily.csv
cat corrected/daily.csv
