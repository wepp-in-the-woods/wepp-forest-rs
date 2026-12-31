#!/usr/bin/env bash
# Manual use only. Call from the repository root with a fresh scratch directory.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
work=$(realpath "${1:?supply an empty scratch directory}")
archive=/workdir/scratch/forest-d5-sync.s8f9PY
decks=/workdir/scratch/forest-drainage.OxzfJB/extra
python=$PWD/.venv/bin/python
(cd "$archive" && sha256sum -c "$here/../d5_sync/binaries.sha256")
"$python" -B "$here/impact_runs.py" "$work" "$archive" "$decks"
deps=$archive/model/target/release/deps
contract=("$deps"/libwepp_forest_input_contract-*.rlib)
test "${#contract[@]}" -eq 1
rustc --edition=2024 -O "$here/hours.rs" -L "dependency=$deps" \
    --extern "openwepp_input_contract=${contract[0]}" -o "$work/hours"
for group in archive planes
do
    "$python" -B "$here/exports.py" "$work" "$archive" "$group"
done
"$python" -B "$here/consequences.py" "$work" "$archive" "${@:2}"
"$python" -B "$here/context_days.py" "$work"
"$python" -B "$here/winter_runs.py" "$work/winter" "$archive"
"$python" -B "$here/frost_runs.py" "$work/pond" "$archive"
"$python" -B "$here/winter_check.py" "$work" "$archive"
"$python" -B "$here/figures.py" "$work"
"$python" -B "$here/verify.py" "$work"
