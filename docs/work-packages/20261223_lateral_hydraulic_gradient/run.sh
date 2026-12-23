#!/usr/bin/env bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
root=/home/workdir/wepp-forest-rs
p=$root/.venv/bin/python
dest=$(mktemp -d /home/workdir/wepp-gradient-replay-XXXXXXXX)
printf 'Replay in %s\n' "$dest"
cd "$dest"
mkdir results raw
cp -R "$src/code" .
git clone -q --shared --no-checkout "$root" base
git -C base checkout -q --detach 79a14fcfcb8f61d08269d4b95d535eaa257c793a
lp=docs/work-packages/20261223_blackwood_diagnosis/lateral
(
 cd base
 git diff --exit-code 82b081a8 HEAD -- src Cargo.toml Cargo.lock examples third_party
 bash "$lp/coweeta.sh" ../probe ../results/coweeta.csv
 for f in coweeta.csv coweeta-steps.csv; do cmp "$lp/$f" "../results/$f"; done
) >raw/baseline.log 2>&1
bash code/open.sh
"$p" -B code/blackwood.py >raw/observe.log 2>&1
cmp "$src/results/inputs.csv" results/inputs.csv
"$p" -B code/parse.py >raw/parse.log
"$p" -B code/prepare.py
bash code/test.sh >raw/extra.log 2>&1
"$p" -B code/extract.py
"$p" -B code/analyze.py >raw/analysis.log
"$p" -B code/report.py
/workdir/wepppy/.venv/bin/python -B code/browser.py >raw/browser.log
cat raw/browser.log
