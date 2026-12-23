#!/usr/bin/env bash
# Manual only. From the repository root supply P25, S8 capture and a new directory.
set -euo pipefail
m=$(realpath "${1:?P25/full/distributed}")
cal=$(realpath "${2:?S8 calibration directory}")
mkdir "${3:?new scratch directory}"
w=$(realpath "$3")
s=$(cd "$(dirname "$0")" && pwd)
p=$PWD/.venv/bin/python
rev=41cb7ccfc3e4735a5363ae7931b6f86c6d2bc565
a=$s/../../20261222_s8_blackwood/calibration
mkdir -p "$w/tree" "$w/full"/{runs,snap}
git archive "$rev" Cargo.toml Cargo.lock src third_party examples | tar xf - -C "$w/tree"
cp "$m/runs/"{width.toml,width.slp,pw0.chn,pw0.man,pw0.cli,pw0.sol,pw0.str,chan.inp,gwcoeff.txt,pmetpara.txt} "$w/full/runs/"
ln -s "$m/output" "$w/full/output"
(
  cd "$w/tree"
  "$p" -B "$a/mc4/insert.py"
  cargo build --release --locked
  cp target/release/wepp-forest-rs "$w/channels"
)
(
  cd "$w/full"
  /usr/bin/time -v "$w/channels" watershed runs/width.toml out --threads 14 --pass-memory-mib 4096 > "$w/route.log" 2>&1
  cmp out/sediment_budget.csv "$m/out/sediment_budget.csv"
  cmp out/interchange/ebe_pw0.parquet "$m/out/interchange/ebe_pw0.parquet"
  touch "$w/captured"
)
"$p" -B "$s/schedule.py" "$w"
"$p" -B "$s/probe.py" "$w"
(cd "$w/tree" && cargo build --release --locked && cp target/release/wepp-forest-rs "$w/hill")
"$p" -B "$s/hills.py" "$w" "$m" 38 > "$w/hills.log"
"$p" -B - "$s/../mc4" "$w" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,sys.argv[1])
import network
network.steps=[600,60]
network.build(Path(sys.argv[2])/'bin')
PY
bash "$s/finish.sh" "$w" "$m" "$cal"
