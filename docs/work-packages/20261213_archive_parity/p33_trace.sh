#!/usr/bin/env bash
# Run from wepp-forest-rs. Both builds and all controls stay in scratch.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?supply a new scratch directory}")
forest=$(realpath "${2:?supply a Forest clone}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work" CARGO_TARGET_DIR="$work/target"
case ${3:-parent} in
    parent)
        native_rev=52d906163998460aa524ed3185dfa8350083feb6
        rust_rev=5db661768e97916d4bb522d96e12e58fb0d3f98d
        ;;
    fixed)
        native_rev=12d793fd3116a409029e306a2d2e579de961e14e
        rust_rev=1156591dc553eead1bb8b8c591f7b0df0978e6fd
        ;;
    *) exit 2 ;;
esac
git -C "$forest" archive "$native_rev" src fpm-src | tar -xC "$work"
mkdir "$work/rs"
git archive "$rust_rev" Cargo.lock Cargo.toml src examples third_party | tar -xC "$work/rs"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../native
    if [[ ${3:-parent} == fixed ]]; then
        # The native exit moved down two lines. Rust now assigns all
        # three outputs after water_use, outside the old conditional.
        sed 's/-1056,0 +1072/-1058,0 +1074/' "$pkg/p33_native.diff" >../native.diff
        sed '/^@@ -1593/,+1c@@ -1581,0 +1598,4 @@
             /^+ .*annual_state.water_stress, column.layers.*st);/a+            }
             s/-172,0 +173/-180,0 +181/' "$pkg/p33_rust.diff" >../rust.diff
    else
        cp "$pkg/p33_native.diff" ../native.diff
        cp "$pkg/p33_rust.diff" ../rust.diff
    fi
    patch --fuzz=0 -p2 <../native.diff
    make -j12 wepp_hill
    cd ../rs
    cargo build --release --locked
    cp "$CARGO_TARGET_DIR/release/wepp-forest-rs" ../clean_rs
    patch --fuzz=0 -p1 <../rust.diff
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
    if [[ ${3:-parent} == fixed ]]; then
        cmp "zero/633/$name" "trace/633/$name"
    fi
done
python3 - "${3:-parent}" <<'PY'
from pathlib import Path
from struct import pack
import sys

fixed = sys.argv[1] == "fixed"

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
            assert stress == (fixed or model == "rust")
        else:
            assert bits(carry) == bits(4.25020698e-6)
            assert stress == (fixed or mode != "zero")
        if fixed:
            crop = {"forest": (0.00489842705, 0.0455060266),
                    "rust": (0.004898426, 0.04550602)}
            assert list(map(bits, row("PRE", 171)[-2:])) == list(map(bits, crop[model]))
        print(model, mode, "EP", before[1], "carry", carry, "stress",
              before[3], "->", stress, "next biomass/LAI", row("PRE", 171)[-2:])
PY
