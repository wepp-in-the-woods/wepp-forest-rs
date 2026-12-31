#!/usr/bin/env bash
# Run from repository root with the original S12 P25/base and new scratch space.
set -euo pipefail
ulimit -c 0
base=$(realpath "$1")
mkdir -p "$2"
work=$(realpath "$2")
study=$(realpath "$(dirname "$0")")
replay="$study/../../20261223_blackwood_diagnosis/spring/replay.py"
python=$PWD/.venv/bin/python
cargo build --release --locked
mkdir "$work/full" "$work/base"
cp target/release/wepp-forest-rs "$work/full/model"
cp -R "$base/runs" "$base/status" "$work/base/"
"$python" -B - "$work/base/runs" <<'PY'
from pathlib import Path
import sys
import tomllib

root = Path(sys.argv[1])
for deck in [root / f"p{h}.run.toml" for h in range(1, 602)] + [root / "width.toml"]:
    text = deck.read_text()
    control = tomllib.loads(text)
    assert control["years"] == 46
    assert control["inputs"]["snow"] == {"rst": -1.5, "newsnw": 100., "ssd": 250.}
    control["inputs"]["snow"]["precipitation_phase"] = "harder_pomeroy_hourly"
    text = text.replace("[inputs.snow]", '[inputs.snow]\nprecipitation_phase = "harder_pomeroy_hourly"')
    assert tomllib.loads(text) == control
    deck.write_text(text)
PY
run_mode() {
    /usr/bin/time -v "$python" -B "$replay" "$work/base" "$work/full" "$1" \
        --workers "$2" --threads 16 > "$work/$1.log" 2>&1
}
run_mode distributed 39 & dist=$!
run_mode standard 7 & std=$!
status=0
wait "$std" || status=1
wait "$dist" || status=1
exit "$status"
