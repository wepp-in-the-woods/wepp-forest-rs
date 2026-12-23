#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "${1:?Pass the wepp-forest-rs repository root}" && pwd)
cd "$(dirname "$0")"
rev=260dc20c940a91834afe1c781706e31eb6d2cd16
python="${2:-$repo/.venv/bin/python}"
for input in width.slp pw0.str pw0.chn; do
    gzip -dc "$input.gz" > "$input"
done
sha256sum -c inputs.sha256
echo 'case,amplitude,rise_s,roughness,step_s,order,id,width,focal,slope,length,path_m,qref,celerity,cells,k,x,c1,c2,c3,above,negative,peak_in,peak_out,peak_offset_s,lag_s,total_lag_s,pulse_m3,in_m3,out_m3,storage_m3,residual_m3' > trace.csv
head -1 trace.csv > split.csv
for step in 600 120 60 30 10 5; do
    "$python" -B extract.py "$repo" "$rev" "$step"
    cargo run --locked --offline -j2 --release >> trace.csv
    cargo run --locked --offline -j2 --release -- --split >> split.csv
done
"$python" -B report.py | tee results.txt
