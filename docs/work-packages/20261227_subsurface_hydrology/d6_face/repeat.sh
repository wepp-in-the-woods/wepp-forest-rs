#!/usr/bin/env bash
# Offline, manual diagnostic. Start in the repository root with an empty directory.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
w=$(realpath "$1")
test -z "$(ls -A "$w")"
py=$PWD/.venv/bin/python
"$py" -B "$here/../d6/panel.py" > "$w/panel.csv"
cmp "$w/panel.csv" "$here/../d6/panel.csv"
"$py" -B "$here/snapshot.py" "$w"
(cd "$w" && sha256sum -c "$here/opening.sha256")
rustc -O --edition=2024 "$here/field.rs" -o "$w/field"
"$w/field" "$w/snapshot.csv" >"$w/field.csv" &
clock=$!
"$w/field" "$w/snapshot.csv" refine >"$w/refinement.csv" &
flat=$!
"$py" -B "$here/terrain.py" "$w"
"$w/field" "$w/snapshot.csv" refine "$w/terrain.csv" >"$w/profile.csv" &
profile=$!
rustc -O --edition=2024 "$here/wave.rs" -o "$w/wave"
"$w/wave" >"$w/wave.csv"
"$py" -B "$here/uniform.py" "$w"
"$py" -B "$here/december.py" "$w" >"$w/december.log"
wait "$clock"
wait "$flat"
wait "$profile"
"$py" -B "$here/check.py" "$w"
"$py" -B "$here/limit.py" "$w"
for name in wave december uniform field refinement profile limit; do
    cmp "$w/$name.csv" "$here/$name.csv"
done
