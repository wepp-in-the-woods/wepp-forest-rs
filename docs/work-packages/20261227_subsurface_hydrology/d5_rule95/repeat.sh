#!/usr/bin/env bash
# Manual, offline, from the repository root. Existing D1 and D2 archives required.
set -euo pipefail
d=$(realpath "$(dirname "$0")")
w=$(mktemp -d /workdir/scratch/forest-rule95.XXXXXX)
printf 'Fresh scratch %s\n' "$w"
py=.venv/bin/python
(cd "$d" && "$OLDPWD/$py" -B -c 'from contrasts import check_inputs; check_inputs()')
"$py" -B "$d/run.py" "$w" >"$w/builds.log"
"$py" -B "$d/planes.py" "$w" >"$w/planes.log"
deps="$w/stock/target/release/deps"
libs=("$deps"/libwepp_forest_input_contract-*.rlib)
test "${#libs[@]}" -eq 1
rustc --edition 2024 -O "$d/../d5_sensitivity/hours.rs" -L "dependency=$deps" \
  --extern "openwepp_input_contract=${libs[0]}" -o "$w/hours"
for group in hills planes; do
    "$py" -B "$d/reduce.py" "$w" "$group"
done
"$py" -B "$d/contrasts.py" "$w"
for file in "$d"/*.csv; do
    cmp "$file" "$w/$(basename "$file")"
done
