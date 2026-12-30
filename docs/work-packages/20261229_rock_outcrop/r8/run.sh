#!/bin/bash
# Three matched single-worker jobs on the same archived hill, plus the fractional cases.
set -eu
baseline=$(realpath "$1")
candidate=$(realpath "$2")
cd "$3"
hill=$4
shift 4
for case in "$@"; do
    bin=$candidate
    input=$case
    if [[ $case == base ]]; then bin=$baseline; input=legacy; fi
    if [[ $case == repeat ]]; then input=D0; fi
    /usr/bin/time -o "$hill/$case.time" -f '%e,%U,%S,%M' "$bin" write-pass "$hill/$input.toml" \
        >"$hill/$case.hbp" 2>"$hill/$case.log"
done
