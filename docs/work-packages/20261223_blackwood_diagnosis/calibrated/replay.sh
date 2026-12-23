#!/usr/bin/env bash
# From the repository root. The third argument must be a new directory.
set -euo pipefail
ulimit -c 0
cal=$(realpath "${1:?S8 calibration archive}")
source25=$(realpath "${2:?P25/base archive}")
mkdir "${3:?new directory}"
work=$(realpath "$3")
study=$(cd "$(dirname "$0")" && pwd)
code="$study/../lateral/availability/code"
root=$PWD
p=$root/.venv/bin/python
rev=fd74808543b620dd1bed8b90b78678e1c182919e
git diff --exit-code "$rev" -- Cargo.toml Cargo.lock src third_party examples
cargo build --release --locked
mkdir -p "$work/P25/full"
cp target/release/wepp-forest-rs "$work/P25/full/model"
cp -R "$source25" "$work/P25/base"
cd "$work"
# Every case starts from January 1980 and routes its own 601 new passes.
(/usr/bin/time -v "$p" -B "$code/native25.py" "$root" "$cal") >native.log 2>&1 & native=$!
rust() {
  /usr/bin/time -v "$p" -B "$study/../spring/replay.py" "$work/P25/base" \
    "$work/P25/full" "$1" --workers "$2" --threads 16
}
rust distributed 35 >distributed.log 2>&1 & dist=$!
# Stagger the two shorter hillslope batches on a 48-core host.
while [[ ! -f F25/p120_t15/passes.sha256 ]]; do
  if ! kill -0 "$native" 2>/dev/null; then wait "$native"; exit 1; fi
  sleep 5
done
rust standard 11 >standard.log 2>&1 & std=$!
wait "$std"
wait "$dist"
wait "$native"
bash "$study/finish.sh" "$root" "$work"
