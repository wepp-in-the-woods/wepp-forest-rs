#!/usr/bin/env bash
set -euo pipefail
work=$(realpath "$1")
forest=$(realpath "$2")
pkg=$(dirname "$(realpath "$0")")
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
mkdir "$work/distinct"
for id in $(awk -F, 'NR>1 && $1==$5 {print $1}' "$work/cases.csv"); do
    ln -s "$work"/canonical/runs/p"$id".* "$work/distinct/"
done
ln -s "$work"/canonical/runs/*.txt "$work/distinct/"
for rev in f24c957e3633898e0fd4cbbea5ae08c781f29dba 803db03292e8145346b4506640b243c845856fec; do
    dest="$work/${rev:0:8}"
    mkdir "$dest"
    git -C "$forest" archive "$rev" src |tar -xf - -C "$dest"
    PATH=/usr/bin:/bin:$PATH make -C "$dest/src" -j12 wepp_hill > "$dest/build.log" 2>&1
    "$py" -B "$pkg/native.py" "$work/distinct" "$dest/src/wepp_hill" "$dest/results"
done
