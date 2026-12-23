#!/usr/bin/env bash
# Sample the clean release on a separate physical core. Exclude from timing.
set -euo pipefail
work=$(realpath "$1")
prior=$(realpath "$2")
case "$3" in
    sample) cpu=8; options=() ;;
    stacks) cpu=12; options=(-m 8M --call-graph dwarf,8192) ;;
    *) exit 2 ;;
esac
for id in 485 1143 1 1617 1660; do
    dest="$work/$3/$id"
    mkdir -p "$dest"
    cp -r "$prior/$id/runs" "$dest/"
    sed -i "s|$prior/$id/budget.csv|$dest/budget.csv|" "$dest/runs/hill.toml"
    (
        cd "$dest"
        taskset -c "$cpu" perf record "${options[@]}" -e cycles:u -F 997 -o perf.data -- \
            "$work/model" hillslopes out runs/hill.toml --threads 1 2> log
        diff -qr "$prior/$id/out" out
        if test -f "$prior/$id/budget.csv"; then
            cmp "$prior/$id/budget.csv" budget.csv
        fi
        if [[ $3 == stacks ]]; then
            perf script -F period,ip,sym,dso -i perf.data > frames.txt
        else
            perf report --stdio --no-children --sort dso,symbol --show-total-period \
                -i perf.data -t '|' > report.txt
        fi
        echo "$id sampled"
    )
done
