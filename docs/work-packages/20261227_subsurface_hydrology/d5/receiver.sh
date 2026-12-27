#!/usr/bin/env bash
set -eu
d=$(realpath "$(dirname "$0")")
work=$(realpath "$1")
dest="$work/receiver"
mkdir "$dest"
src="$work/2-8/model"
cp -R "$src"/{src,third_party,Cargo.toml,Cargo.lock,examples} "$dest"
if grep -Fq "self.opening[i]=l.st;" "$dest/src/continuous/soil.rs"; then guard=true; else guard=false; fi
echo "const GUARDED:bool=$guard;" >>"$dest/src/continuous/driver.rs"
cat "$d/receiver.rs" >>"$dest/src/continuous/driver.rs"
git archive 69ba651b docs/work-packages/{20261212_alfalfa_frost,20261212_tile_inlet,20261213_hourly_tile,20261213_sediment_precision} | tar -x -C "$dest"
cd "$dest"
echo partial >study-arm
echo room >trial
cargo test --locked --lib -j 6 -- depth_receipt --nocapture --test-threads=1
