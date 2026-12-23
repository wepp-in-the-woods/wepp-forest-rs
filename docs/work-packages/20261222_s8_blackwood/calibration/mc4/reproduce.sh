#!/usr/bin/env bash
# Manual only. Run from the repository with calibration as the first argument.
set -euo pipefail
root=$PWD
here=$(cd "$(dirname "$0")" && pwd)
cal=$(cd "${1:?Pass the calibration directory}" && pwd)
mc="${2:?Pass an unused absolute path for the experiment}"
p=$root/.venv/bin/python
test "${mc:0:1}" = /
mkdir "$mc"
mkdir "$mc/tree"
git archive 260dc20c940a91834afe1c781706e31eb6d2cd16 | tar -xf - -C "$mc/tree"
(
  cd "$mc/tree"
  "$p" -B "$here/build.py" "$mc" 600 300 150 60 30 15 5
  "$p" -B "$here/insert.py"
  cargo build --release --locked
)
for n in 040 100; do
  ref=$cal/final/p120_t15
  if [[ "$n" = 100 ]]; then ref=$cal/final-roughness/n100; fi
  (
    mkdir "$mc/n$n"
    cd "$mc/n$n"
    mkdir runs snap
    for f in width.toml width.slp pw0.{chn,man,cli,sol,str} chan.inp gwcoeff.txt pmetpara.txt; do
        cp "$ref/runs/$f" runs/
    done
    ln -s "$cal/final/p120_t15/output" output
    "$p" - <<'PY'
from pathlib import Path
p=Path('runs/chan.inp')
rows=p.read_bytes().splitlines(keepends=True)
assert rows[0].split()[1]==b'600' and rows[3].strip()==b'916'
p.write_bytes(b'3'+rows[0][1:]+b''.join(rows[1:]))
PY
    "$mc/tree/target/release/wepp-forest-rs" watershed runs/width.toml out --threads 4 --pass-memory-mib 4096
    cmp out/sediment_budget.csv "$ref/out/sediment_budget.csv"
  )
done
for event in jan97 dec05 jan17 apr18 oct21; do
  for step in 600 300 150 60 30 15 5; do
    for n in 040 100 same; do
      dir="$mc/results/$event/$n-$step"
      mkdir -p "$dir"
      if [[ "$n" = same ]]; then
        "$mc/route$step" "$mc/n040/snap" "$event" "$dir" 0.100
      else
        "$mc/route$step" "$mc/n$n/snap" "$event" "$dir"
      fi
    done
  done
done
"$p" -B "$here/summary.py" "$mc" "$mc"
