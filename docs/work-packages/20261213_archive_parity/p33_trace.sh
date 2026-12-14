#!/usr/bin/env bash
# Run from wepp-forest-rs. Both builds and all controls stay in scratch.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?supply a new scratch directory}")
forest=$(realpath "${2:?supply a Forest clone}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work" CARGO_TARGET_DIR="$work/target"
git -C "$forest" archive 52d906163998460aa524ed3185dfa8350083feb6 src fpm-src | tar -xC "$work"
mkdir "$work/rs"
git archive 5db661768e97916d4bb522d96e12e58fb0d3f98d Cargo.lock Cargo.toml src examples third_party | tar -xC "$work/rs"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../native
    patch --fuzz=0 -p2 <"$pkg/p33_native.diff"
    make -j12 wepp_hill
    cd ../rs
    cargo build --release --locked
    cp "$CARGO_TARGET_DIR/release/wepp-forest-rs" ../clean_rs
    patch --fuzz=0 -p1 <"$pkg/p33_rust.diff"
    cargo build --release --locked
) >"$work/build.log" 2>&1

for mode in clean observed zero trace prior; do
    unset P33_CONTROL
    native="$work/src/wepp_hill"
    rust="$CARGO_TARGET_DIR/release/wepp-forest-rs"
    # EP (m), PLAINT (m), incoming stress, after growth on 2010/170 only.
    case $mode in
        clean) native="$work/native"; rust="$work/clean_rs" ;;
        zero) export P33_CONTROL="0 4.25020698e-6 0" ;;
        trace) export P33_CONTROL="4.1961436e-14 4.25020698e-6 0" ;;
        prior) export P33_CONTROL="0 4.25020698e-6 1" ;;
    esac
    python3 -B "$pkg/run.py" "$work/$mode" "$native" "$native" "$rust" --only 633
    grep -q ',,ok,ok$' "$work/$mode/status.csv"
    python3 -B "$pkg/compare.py" "$work/$mode" --only 633
    echo "$mode"
    grep -E '^633,(soil_water_total_mm|transpiration_mm|runoff_mm),' "$work/$mode/metrics.csv"
done
cd "$work"
for name in rust/daily.csv forest/output/H33.{wat,element}.dat; do
    cmp "clean/633/$name" "observed/633/$name"
    cmp "trace/633/$name" "prior/633/$name"
done
python3 - <<'PY'
from pathlib import Path
from struct import pack

def bits(x):
    return pack("f", float(x))

for model in ("forest", "rust"):
    for mode in ("observed", "zero", "trace", "prior"):
        log = Path(mode, "633", model, "log").read_text().splitlines()
        rows = [s.split() for s in log if s.strip()]
        if mode == "observed" and model == "forest":
            stale = [row[1:3] for row in rows if row[0] == "STALE"]
            assert stale == [["2010", "170"]], stale
        def row(tag, day):
            values, = [r[2:] for r in rows if r[:2] == [tag, str(day)]]
            return list(map(float, values))
        before = row("PRE", 170)
        actual, carry, stress, soil = row("POST", 170)
        assert actual == soil == 0 and carry == before[2] > 0
        assert bits(before[0]) == bits(0.0683464259)
        if mode == "observed":
            print(model, "PM", row("PM", 170))
            assert stress == (model == "rust")
        else:
            assert bits(carry) == bits(4.25020698e-6)
            assert stress == (mode != "zero")
        print(model, mode, "EP", before[1], "carry", carry, "stress",
              before[3], "->", stress, "next biomass/LAI", row("PRE", 171)[-2:])
PY
