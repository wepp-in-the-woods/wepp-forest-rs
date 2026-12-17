#!/usr/bin/env bash
# Retain all differences. Run from the repository root after checks.sh.
set -euo pipefail
before=$(realpath "${1:?reference executable}")
out=$(realpath "${2:?new scratch directory}")
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
packages=docs/work-packages
irrigation="$packages/20261216_mr03_mr04_irrigation"
after="$PWD/target/release/wepp-forest-rs"
mkdir "$out"
unset WEPP_WQ_BUDGET_FILE WEPP_WQ_CONFIG
sha256sum "$before" "$after" > "$out/binaries.sha256"
bash "$packages/20261216_midnight_rollover/compare-ownership.sh" \
    "$before" "$after" "$out/five" > "$out/five.log" 2>&1 || {
    tail -20 "$out/five.log" >&2
    exit 1
}
"$py" -B "$packages/20261216_mr02_winter/histories.py" "$out/five" > "$out/histories.csv"
# compare-ownership retains unequal files in this mode. Check that both sides
# exist and make the 25 byte comparisons explicit, including the HBP versions.
"$py" -B - "$out/five" > "$out/files.csv" <<'PY'
import csv
import filecmp
from pathlib import Path
import struct
import sys

def version(path):
    with path.open("rb") as stream:
        magic, major, minor = struct.unpack("<8sHH", stream.read(12))
        if magic != b"WFPHBP01":
            raise ValueError(path)
        return f"{major}.{minor}"

runs = sorted(Path(sys.argv[1]).glob("*/results"))
if len(runs) != 5:
    raise ValueError("expected five histories")
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["history", "view", "identical", "old_hbp", "new_hbp"])
for run in runs:
    for view in ("daily", "element", "outlet", "boundary", "hbp"):
        old, new = (run / f"{side}.{view}" for side in ("old", "new"))
        versions = (version(old), version(new)) if view == "hbp" else ("", "")
        writer.writerow([run.parent.name, view, filecmp.cmp(old, new, shallow=False), *versions])
PY
mkdir "$out/p2"
for stage in parent revised; do
    binary=$before
    if [[ $stage == revised ]]; then binary=$after; fi
    root="$out/p2/$stage"
    "$py" -B "$irrigation/replay.py" "$root" --binary "$binary" > "$root.log"
    "$py" -B "$irrigation/replay.py" "$root-daily" --binary "$binary" --daily > "$root-daily.log"
done
"$py" -B "$irrigation/audit.py" "$out/p2" > "$out/p2/audit.log"
grep 'OFE-days' "$out/five.log"
grep '^hourly,furrow-\(early\|late\),sed_leave_kg_m,' "$out/p2/comparisons.csv"
