#!/usr/bin/env bash
# Manual D5 replay only. Use a new private scratch root.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
work=$(realpath "${1:?provide a new empty scratch directory}")
test -d "$work"
test -z "$(ls -A "$work")"
archive=/workdir/scratch/forest-d5-sync.s8f9PY
impact=/workdir/scratch/forest-d5-impact.HkVQ58
native=/workdir/wepp-forest
python=$PWD/.venv/bin/python
(cd "$archive" && sha256sum -c "$here/../d5_sync/binaries.sha256")
deps=$archive/model/target/release/deps
contract=("$deps"/libwepp_forest_input_contract-*.rlib)
test "${#contract[@]}" -eq 1
rustc --edition=2024 -O "$here/../d5_sensitivity/hours.rs" -L "dependency=$deps" \
    --extern "openwepp_input_contract=${contract[0]}" -o "$work/hours"
"$python" -B "$here/annual.py" "$work" "$archive" "$impact"
"$python" -B "$here/thaw_build.py" "$work" "$archive"
cmp "$work/surface.diff" "$here/surface.diff"
(cd "$work" && sha256sum -c "$here/sources.sha256")
"$python" -B "$here/trials.py" "$work" "$archive"
"$python" -B "$here/evaluate.py" "$work" "$archive"
"$python" -B "$here/watch.py" "$work" "$archive"
(cd "$work" && sha256sum -c "$here/watch_sources.sha256")
"$python" -B "$here/forcing.py" "$work" "$archive"
"$python" -B "$here/figures.py" "$work"
"$python" -B "$here/native.py" "$work" "$native"
"$python" -B "$here/verify.py" "$work"
