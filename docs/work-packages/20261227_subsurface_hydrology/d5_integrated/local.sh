#!/usr/bin/env bash
set -euo pipefail
i=$(realpath "$(dirname "$0")")
d=$(dirname "$i")/d4
w=$(realpath "$1")
py=$PWD/.venv/bin/python
# D4's homogeneous columns must call the candidate and recover the same pair.
cp "$d/loss.rs" "$i/integral.rs" "$w/"
sed 's/^use loss::losses;/include!("integral.rs");\nfn losses(w:f64,source:f64,dt:f64,kv:f64,kh:f64,vertical:f64,horizontal:f64)->(f64,f64){BinLaw{dt,kv,kh,vertical,horizontal}.integrated([w;3],source,f64::INFINITY)}/' "$d/bench.rs" >"$w/local.rs"
sed -i 's/        losses(/        loss::losses(/' "$w/integral.rs"
grep -q 'loss::losses(' "$w/integral.rs"
rustc --edition 2024 -O "$w/local.rs" -o "$w/local"
"$w/local" >"$w/out"
"$py" -B "$d/check.py" "$w" >"$w/d4.log"
for f in ref linear; do cmp "$w/$f.csv" "$d/$f.csv"; done
diff <(cut -d, -f1-12 "$w/trials.csv") <(cut -d, -f1-12 "$d/trials.csv")
