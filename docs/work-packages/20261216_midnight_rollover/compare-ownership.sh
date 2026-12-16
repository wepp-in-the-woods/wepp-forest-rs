#!/usr/bin/env bash
# From the repository root, supply the two release executables in revision order.
set -euo pipefail
before=${1:?expected parent executable}
after=${2:?expected revised executable}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

compare() {
    local name=$1 deck=$2 id=$3
    local view
    for view in daily element outlet boundary; do
        "$before" run "$deck" --output "$view" > "$work/old.csv"
        "$after" run "$deck" --output "$view" > "$work/new.csv"
        cmp "$work/old.csv" "$work/new.csv"
        if [[ $view == daily ]]; then
            printf '%s: %d OFE-days\n' "$name" "$(( $(wc -l < "$work/new.csv") - 1 ))"
        fi
    done
    "$before" write-pass "$deck" "$id" > "$work/old.hbp"
    "$after" write-pass "$deck" "$id" > "$work/new.hbp"
    cmp "$work/old.hbp" "$work/new.hbp"
}

compare McCall tests/fixtures/run-files/mccall.run.toml 25
compare McMinnville tests/fixtures/run-files/road.run.toml 1
for run in cloud/si/single-input-acceptance-20260925/wepp/runs/p1.run \
           agriculture/corn-soybean-wheat-alfalfa-4yrs-consv-till/p2.run \
           management/release_audit/sprinkler-both/p2.run; do
    name=$(basename "$(dirname "$run")")
    deck="$work/$name/runs/${run##*/}"
    python3 tools/stage_hillslope.py "$run" "$work/$name"
    python3 tools/convert_run.py "$deck"
    id=${run##*/p}
    compare "$run" "$deck.toml" "${id%.run}"
done
