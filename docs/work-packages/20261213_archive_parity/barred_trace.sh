#!/usr/bin/env bash
# Run from wepp-forest-rs. No changes to either checkout.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?supply a new scratch directory}")
forest=$(realpath "${2:?supply a Forest clone}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
git -C "$forest" archive 0f764214dbc6a4c13e98fb0adb2bd449e7ac3da1 src fpm-src | tar -xC "$work"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../clean
    patch --fuzz=0 -p2 <"$pkg/barred_native.diff"
    make -j12 wepp_hill
) >"$work/build.log" 2>&1
mkdir "$work/rs"
git archive c22c6ee3212e6ba760c3ebd9c1e950985c616cde Cargo.lock Cargo.toml src examples third_party | tar -xC "$work/rs"
# Pass the actual 24 hourly depths captured by DISAG to Rust.
cat >"$work/rs/examples/barred.rs" <<'RS'
fn main() {
    for line in std::io::stdin().lines() {
        let values: Vec<f32> = line.unwrap().split_whitespace().skip(1)
            .map(|v| v.parse().unwrap()).collect();
        let hourly: [f32; 24] = values.try_into().unwrap();
        let fit = wepp_forest_rs::event::melt_shape(&hourly).unwrap();
        for (end, rate) in fit {
            println!("{end} {rate}");
        }
        println!();
    }
}
RS
(
    cd "$work/rs"
    export CARGO_TARGET_DIR="$work/rs/target"
    cargo build --release --locked --bin wepp-forest-rs --example barred
) >>"$work/build.log" 2>&1
bin="$work/rs/target/release"
python3 -B "$pkg/run.py" "$work/base" "$work/clean" "$work/clean" "$bin/wepp-forest-rs" --only 413
for lane in observe control; do
    dir="$work/$lane/413"
    mkdir -p "$dir"
    cp "$work/base/status.csv" "$work/$lane/"
    ln -s "$work/base/413/rust" "$dir/rust"
    python3 -B tools/stage_hillslope.py cloud/ba/barred-pro/wepp/runs/p22.run "$dir/forest"
    (
        cd "$dir/forest/runs"
        if [[ $lane == control ]]; then touch unit_scale; fi
        "$work/src/wepp_hill" <p22.run >../log
        grep -q 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' ../log
    )
    python3 -B "$pkg/compare.py" "$work/$lane" --only 413
    grep '^413,runoff_mm,' "$work/$lane/metrics.csv"
done
for field in wat element; do
    cmp "$work/base/413/forest/output/H22.$field.dat" "$work/observe/413/forest/output/H22.$field.dat"
done
grep '^ HOURS' "$work/observe/413/forest/log" | "$bin/examples/barred" >"$work/fit.txt"
python3 - "$work" <<'PY'
from pathlib import Path
from struct import pack
import sys

root = Path(sys.argv[1])
def rows(lane, key):
    lines = (root / lane / '413/forest/log').read_text().splitlines()
    return [s.split()[1:] for s in lines if s.startswith(' ' + key + ' ')]

def bits(pair):
    return pack('ff', *map(float, pair))

uniform = rows('observe', 'UNIFORM')
print('Equal wet hours with IP > 1', len(uniform), 'first', uniform[0])
assert uniform[0][:2] == ['1986', '118']
hours = rows('observe', 'HOURS')
assert hours == rows('control', 'HOURS')
rust = (root / 'fit.txt').read_text().strip().split('\n\n')
assert len(rust) == len(hours) == 2
for year, profile, expected, fit in zip(('1986', '1993'), hours, (11, 9), rust):
    wet = [float(v) for v in profile if float(v) > 0]
    assert len(wet) == expected and len(set(wet)) == 1
    target = wet[0] / 3600
    matched = [r[2:4] for r in rows('control', 'FIT') if r[0] == year]
    assert list(map(bits, matched)) == [bits(s.split()) for s in fit.splitlines()]
    assert float(matched[0][1]) > target
    native = [r[2:4] for r in rows('observe', 'FIT') if r[0] == year]
    if year == '1986':
        assert native == matched
    else:
        assert len({r[1] for r in native}) == 1
    print(year, 'm/s expected, Forest, unit scale and Rust', target, native[0][1], matched[0][1])
for lane in ('observe', 'control'):
    for key in ('MELT', 'INPUT', 'EXCESS', 'RECESS'):
        print(lane, key, *rows(lane, key)[-1])
PY
