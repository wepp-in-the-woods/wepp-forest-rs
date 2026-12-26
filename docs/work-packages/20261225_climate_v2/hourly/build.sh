#!/bin/bash
# Run from Forest root. Use the Cargo-selected crate files, including local patches.
set -eu
v=docs/work-packages/20261225_climate_v2/hourly
mkdir -p "$1"
cp "$v/air.rs" src/continuous/phase.rs "$1/"
cargo build --locked --message-format=json > "$1/build.jsonl"
.venv/bin/python -B - "$1" <<'PY'
import json, subprocess, sys
from pathlib import Path
root=Path(sys.argv[1])
libs={}
for row in map(json.loads,(root/'build.jsonl').read_text().splitlines()):
    if row["reason"] == "compiler-artifact":
        for f in row["filenames"]:
            if f.endswith(".rlib"):
                libs[row["target"]["name"]]=Path(f)
forest=libs["wepp_forest_rs"]
subprocess.run(["rustc","--edition=2024","-O",root/"air.rs","-o",root/"air",
                "-L",f"dependency={forest.parent}/deps",
                "--extern",f"wepp_forest_rs={forest}",
                "--extern",f'openwepp_climate_runtime_adapter={libs["wepp_forest_climate"]}'],check=True)
PY
