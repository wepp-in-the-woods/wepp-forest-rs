#!/usr/bin/env bash
# Reuse the unmodified passes and routing decks from sediment_calibration/run.sh.
set -euo pipefail
export base=$1 trials=$2 out=$3 exe=$4
mkdir -p "$out"
for site in 10336660 14139800; do
    echo "$base/${site}_current"
    for d in "$trials/$site"/{control*,tau*,k*,rock*}; do
        [[ -d $d ]] && echo "$d"
    done
done | xargs -P 6 -n 1 bash -ec '
    name=${1#"$trials"/}
    if [[ $name == "$1" ]]; then name=${1##*/}; fi
    mkdir -p "$out/$name"
    "$exe" watershed "$1/runs/pw0.run" "$out/$name/routed" --threads 4 --forest-sources > "$out/$name/log" 2>&1
' replay
