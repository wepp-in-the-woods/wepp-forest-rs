#!/usr/bin/env bash
# Manual only. Run from the repository root after staging the parent and profiles.
set -euo pipefail
root=$(realpath "$1")
name=$2
bin=$(realpath "$3")
mkdir "$root/$name"
cd "$root/$name"
cp -r ../base/runs .
ln -s ../base/output output
(cd output && sha256sum --quiet -c ../passes)
if [[ $name = held ]]; then
    cp ../noop/previous.bin control.bin
    cp ../single.slp runs/pw0.slp
else
    cp "../$name.slp" runs/pw0.slp
fi
diff -qr --exclude=pw0.slp ../base/runs runs
sha256sum "$bin" runs/pw0.slp
(time "$bin" watershed runs/pw0.run.toml reports --threads 6) >log 2>&1
tail -3 log
