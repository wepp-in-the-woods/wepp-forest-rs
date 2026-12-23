#!/usr/bin/env bash
# Run after build.sh in a new study directory.
set -euo pipefail
root=$1
cal=$2
p="$root/.venv/bin/python"
lat="$root/docs/work-packages/20261223_blackwood_diagnosis/lateral"
mkdir -p P25/full
cp C25/full/model P25/full/model
"$p" -B - "$cal" "$lat" <<'PY'
import sys, shutil
from pathlib import Path
from collections import Counter
sys.path.insert(0,sys.argv[2])
from ratios import edit
source = Path(sys.argv[1])/"final/p120_t15"
target = Path("P25/base")
shutil.copytree(source/"runs",target/"runs")
shutil.copy(source/"status",target/"status")
counts=Counter()
for h in range(1,602):
    name=f"runs/p{h}.sol"
    counts.update(edit(source/name,target/name,25))
    assert (target/name).read_bytes()==(Path(sys.argv[1])/"lateral/K25/base"/name).read_bytes()
    assert 'rst = -1.5\n' in (target/f"runs/p{h}.run.toml").read_text()
assert counts=={1.:3085,10.:6901}
print(counts, flush=True)
PY
"$p" -B "$lat/../spring/replay.py" "$PWD/P25/base" "$PWD/P25/full" distributed --workers 40 --threads 16
