#!/usr/bin/env bash
set -euo pipefail
here=$(realpath "$(dirname "$0")")
out=$(realpath "$1")
dest="$out/checks"
mkdir "$dest"
cp -R "$out/candidate/model"/{src,third_party,Cargo.toml,Cargo.lock,examples} "$dest"
src="$dest/src/continuous/coupled_soil.rs"
sed -e 's/, 8, true);/, 8, true, true);/' -e 's/, steps, integrated);/, steps, integrated, true);/' "$here/../d5_sync/tests.rs" >>"$src"
cat "$here/sweep_tests.rs" >>"$src"
git archive 69ba651b docs/work-packages/{20261212_alfalfa_frost,20261212_tile_inlet,20261213_hourly_tile,20261213_sediment_precision} | tar -x -C "$dest"
cd "$dest"
echo partial >study-arm
echo room >trial
cargo test --offline --locked --lib -j 6 -- sync_ --nocapture --test-threads=1 >test.log 2>&1
grep '3 passed; 0 failed' test.log
sed -n 's/^.*CASE,//p' test.log | cmp - <(tail -n +2 "$here/../d5_sync/receiver.csv")
