#!/usr/bin/env bash
# Manual D5 follow-up only. Requires a completed control.sh.
set -euo pipefail
s=$(realpath "$(dirname "$0")")
w=$(realpath "$1")
py=$PWD/.venv/bin/python
bash "$s/recheck.sh" "$w"
"$py" -B "$s/exchanges.py" "$w" >"$w/exchanges.log"
for exe in probe bounds contacts; do
    rustc --edition 2024 -O "$s/$exe.rs" -o "$w/$exe"
done
/usr/bin/time -v "$w/probe" "$w" >"$w/probe.csv" 2>"$w/probe.log"
"$w/bounds" >"$w/bounds.csv" 2>"$w/ramp.csv"
"$w/contacts" >"$w/contacts.csv"
MPLCONFIGDIR="$w/mpl" "$py" -B "$s/metrics.py" "$w"
rustc --edition 2024 -O --crate-type cdylib "$s/replay.rs" -o "$w/replay.so"
/usr/bin/time -v "$py" -B "$s/isolate.py" "$w" >"$w/isolate.log" 2>&1
/usr/bin/time -v "$py" -B "$s/room.py" "$w" run >"$w/room.log" 2>&1
"$py" -B "$s/room.py" "$w" reduce
(cd "$w" && sha256sum pulse bench d1/hourly control/model/target/release/wepp-forest-rs room/model/target/release/wepp-forest-rs probe bounds contacts replay.so)
"$py" -B "$s/verify.py" "$w"
