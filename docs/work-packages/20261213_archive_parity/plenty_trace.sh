#!/usr/bin/env bash
# From the Rust repository root, supply a fresh directory and a Forest clone.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?provide a fresh output directory}")
forest=$(realpath "${2:?provide a Forest clone}")
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
mkdir "$work"
git -C "$forest" archive d4fde907ed61838e5b1c88cd76497b2472f9912f src fpm-src | tar -xC "$work"
mkdir "$work/rust"
git archive 9fdc688aaefef44c04ffe7578b9a6ddbd71c6c56 Cargo.toml Cargo.lock examples docs/work-packages src third_party |
    tar -xC "$work/rust"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../native
    patch --fuzz=0 -p2 <"$pkg/plenty_trace.diff"
    make -j12 wepp_hill
) >"$work/build.log" 2>&1
(cd "$work/rust" && cargo build --release --locked --bin wepp-forest-rs)
for lane in clean observed; do
    hill="$work/native"
    if [[ $lane == observed ]]; then hill="$work/src/wepp_hill"; fi
    python3 -B "$pkg/run.py" "$work/$lane" "$hill" "$hill" \
        "$work/rust/target/release/wepp-forest-rs" --only 1458 1467
    python3 -B "$pkg/compare.py" "$work/$lane" --only 1458 1467
    diff <(grep -E '^(1458|1467),' "$pkg/melt_impact.csv") <(tail -n +2 "$work/$lane/metrics.csv")
done
for id in 1458 1467; do
    for field in wat element; do
        cmp "$work/clean/$id/forest/output/"*."$field".dat "$work/observed/$id/forest/output/"*."$field".dat
    done
done
python3 - "$work" <<'PY'
from pathlib import Path
import sys

work = Path(sys.argv[1])
with (work / "inputs").open("w") as out:
    for deck in (1458, 1467):
        dates = []
        lines = iter((work / f"observed/{deck}/forest/log").read_text().splitlines())
        for line in lines:
            fields = line.split()
            if fields[:3] in (["LAST", "1990", "357"], ["LAST", "2009", "349"]):
                print(line)
            if fields[:1] != ["DIFF"]:
                continue
            year, day, ofe, saved, local, layer = map(int, fields[1:7])
            if not dates:
                assert (year, day, ofe) == (1990, 358, 1)
            if (year, day, ofe) in [(1990, 358, 1), (2009, 350, 1)]:
                assert (saved, local, layer) == (1, 2, 2)
                assert float(fields[8]) > float(fields[9])
                inputs = next(lines).split()
                assert inputs[0] == "INPUT" and len(inputs) == 17
                print(deck, line)
                print(*inputs[1:], fields[9], file=out)
                dates.append((year, day))
        assert dates == [(1990, 358), (2009, 350)]
PY
# Exercise the Rust routine only in the scratch source tree.
cd "$work/rust"
patch --fuzz=0 -p1 <"$pkg/plenty_rust.diff"
PLENTY_INPUTS="$work/inputs" cargo test --locked --lib plenty_inputs -- --nocapture
