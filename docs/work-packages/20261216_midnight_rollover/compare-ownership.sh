#!/usr/bin/env bash
# From the repository root, supply the two release executables in revision order.
set -euo pipefail
before=${1:?expected parent executable}
after=${2:?expected revised executable}
# Optional third argument retains all five histories for a numerical
# comparison when the change is expected to affect archived decks.
if [[ -n ${3:-} ]]; then
    work=$3
    mkdir "$work"
else
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
fi
retain=${3:-}

compare() {
    local name=$1 deck=$2 id=$3
    local view dir="$work/$name/results"
    mkdir -p "$dir"
    for view in daily element outlet boundary hbp; do
        if [[ $view == hbp ]]; then
            "$before" write-pass "$deck" "$id" > "$dir/old.$view"
            "$after" write-pass "$deck" "$id" > "$dir/new.$view"
        else
            "$before" run "$deck" --output "$view" > "$dir/old.$view"
            "$after" run "$deck" --output "$view" > "$dir/new.$view"
        fi
        cmp "$dir/old.$view" "$dir/new.$view" || {
            [[ $? == 1 && -n $retain ]] || return 1
        }
        if [[ $view == daily ]]; then
            printf '%s: %d OFE-days\n' "$name" "$(( $(wc -l < "$dir/new.daily") - 1 ))"
        fi
    done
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
    compare "$name" "$deck.toml" "${id%.run}"
done
