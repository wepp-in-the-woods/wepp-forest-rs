#!/usr/bin/env bash
# Manual scratch runs only. Run from the repository root.
set -euo pipefail
i=$(realpath "$(dirname "$0")")
work=$(realpath "$1")
py=$PWD/.venv/bin/python
archive=/workdir/scratch/forest-d5-spatial.oYEka5
test -z "$(ls -A "$work")"
(cd "$archive" && sha256sum -c "$i/inputs.sha256")
cp -RL --reflink=auto "$archive"/{series,forcing}{40,80,160}.npz "$work/"
(cd "$work" && sha256sum -c "$i/inputs.sha256")
out=$work/v2
mkdir "$out"
bash "$i/fixtures.sh" "$out"
bash "$i/local.sh" "$out"
cp "$i/pair.rs" "$out/src/"
rustc --edition 2024 -O "$out/src/pair.rs" -o "$out/pair"
"$out/pair" >"$out/pair.csv"
cp "$i/exact.rs" "$out/src/"
rustc --edition 2024 -O "$out/src/exact.rs" -o "$out/exact"
"$out/exact" >"$out/exact.csv"
"$py" -B "$i/exact.py" "$out/exact.csv"
"$py" -B "$i/check.py" "$out"
/usr/bin/time -v "$py" -B "$i/matched.py" "$out" >"$out/matched.log" 2>&1
/usr/bin/time -vo "$out/partition.log" "$py" -B "$i/split.py" "$out" 2>"$out/counts.csv"
(cd "$out" && sha256sum pair bounds contacts stress probe local exact replay.so partition.so >binaries.sha256)
MPLCONFIGDIR="$work/mpl" "$py" -B "$i/figure.py" "$out"
"$py" -B "$i/verify.py" "$out"
