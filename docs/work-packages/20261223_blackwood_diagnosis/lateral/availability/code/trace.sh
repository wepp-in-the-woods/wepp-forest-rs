#!/usr/bin/env bash
set -euo pipefail
root=$1
cal=$2
p=$root/.venv/bin/python
mkdir -p tracer trace
cp -R tree/{Cargo.toml,Cargo.lock,src,third_party,examples} tracer/
"$p" -B code/observe.py
cp trace/original.rs tracer/src/continuous/soil.rs
for var in D C; do
  if [[ "$var" = C ]]; then cp trace/soil.rs tracer/src/continuous/soil.rs; fi
  (cd tracer && cargo build --release --locked --target-dir ../tree/target -j 6)
  cp tree/target/release/wepp-forest-rs trace/model-$var
  for h in 572 90 417; do
    for ratio in 10 25; do
      inputs=$cal/spring/full/distributed/runs
      if [[ $ratio = 25 ]]; then inputs=$cal/lateral/D25/full/distributed/runs; fi
      trace/model-$var hillslopes "trace/$var$ratio-$h" "$inputs/p$h.run.toml" --threads 1 >"trace/$var$ratio-$h.log" 2>&1 &
      jobs+=("$!")
    done
  done
done
for job in "${jobs[@]}"; do wait "$job"; done
