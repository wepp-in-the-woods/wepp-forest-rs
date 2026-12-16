#!/usr/bin/env bash
# Stage outside both repositories. Keep the native parity failures visible
# while collecting every schedule for the independent area check.
set -euo pipefail
work=$(realpath "${1:?pass a scratch directory}")
forest=${2:-/workdir/wepp-forest}
wq=${3:-/workdir/WEPP-WQ}
rev=b96bfced25b7388e930100693f5549df93375a99
git clone --quiet --local --no-hardlinks --no-checkout "$forest" "$work/forest"
git -C "$forest" archive "$rev" src fpm-src tools \
    docs/ablation/20261207_tile_drain_hydraulics/artifacts/repro/inputs |
    tar -x -C "$work/forest"
bash "$work/forest/tools/build_wepp_wq_pair.sh" "$wq" "$work/pair"
for build in before revised; do
    exe="$work/before"
    if [[ $build == revised ]]; then exe="$PWD/target/release/wepp-forest-rs"; fi
    history="$work/tile-$build"
    # Run the unmodified native comparisons, deferring their failure until
    # after all histories have been staged. No hydrology inputs change.
    PYTHONPATH=tools python3 -B - "$exe" "$work/forest" "$work/pair/wepp_hill" "$history" <<'PY' || status=$?
from pathlib import Path
import sys
import replay_tile as replay

compare = replay.compare
failures = []

def retain(folder, rows):
    try:
        compare(folder, rows)
    except AssertionError:
        failures.append(folder.name)
        print("Native tile comparison failed in", folder, flush=True)

replay.compare = retain
replay.BINARY = Path(sys.argv.pop(1)).resolve()
replay.main()
if failures:
    sys.exit("Failed native tile comparisons: " + str(failures))
PY
    WEPP_TILE_HISTORY="$history" cargo test --release --locked --test tile_pass \
        tile_volume_reaches_importer_once -- --ignored
done
for name in daily hourly disabled rotation multi spray daily_spray; do
    cmp "$work/tile-before/$name/daily.csv" "$work/tile-revised/$name/daily.csv"
done
exit "${status:-0}"
