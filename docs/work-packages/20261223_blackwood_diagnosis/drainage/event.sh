#!/usr/bin/env bash
# Reuse the May 2005 observer for the Nov 6–12, 2002 event in scratch.
set -euo pipefail
cal=$(realpath "$1")/P25/full
work=$(realpath "$2")/event
study=$(realpath "$(dirname "$0")")
mkdir -p "$work/tracer"
git archive fd74808543b620dd1bed8b90b78678e1c182919e Cargo.toml Cargo.lock src third_party examples | tar -x -C "$work/tracer"
cd "$work"
sed -e 's/d.year==2005 \&\& (109..=146)/d.year==2002 \&\& (310..=316)/' \
    -e '/^# Record the lateral demand/,$d' "$study/../lateral/availability/code/observe.py" > trace.py
python3 -B trace.py
(cd tracer && cargo build --release --locked -j 5)
for m in standard distributed; do
  for h in 417 572; do
    tracer/target/release/wepp-forest-rs hillslopes "$m-$h" "$cal/$m/runs/p$h.run.toml" --threads 1 > "$m-$h.log" 2>&1
    cmp "$m-$h/H$h.hbp" "$cal/$m/hills/$h/H$h.hbp"
  done
done
