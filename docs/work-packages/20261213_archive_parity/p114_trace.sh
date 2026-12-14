#!/usr/bin/env bash
# From wepp-forest-rs, supply a new scratch path and a Forest clone.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?new scratch directory}")
forest=$(realpath "${2:?Forest clone}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work" CARGO_TARGET_DIR="$work/target"
git -C "$forest" archive 28b81edd1541d9d4ab5adf8d42e2f981ede3d951 src fpm-src | tar -xC "$work"
mkdir "$work/rs"
git archive ee79979a32b7debab25b159f6a73b51e277ac559 Cargo.toml Cargo.lock src examples third_party docs/work-packages | tar -xC "$work/rs"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../clean
    patch --fuzz=0 -p2 < "$pkg/p114_native.diff"
    make -j12 wepp_hill
    cd ../rs
    cargo build --release --locked
) > "$work/build.log" 2>&1
# Only archive 714, chemistry off.
python3 -B "$pkg/run.py" "$work/base" "$work/clean" "$work/clean" \
    "$work/target/release/wepp-forest-rs" --only 714
grep -q ',,ok,ok$' "$work/base/status.csv"
cd "$work"
for mode in observed recover retain; do
    mkdir -p "$mode/714/forest/output"
    cp -r base/714/forest/runs "$mode/714/forest/"
    ln -s "$work/base/714/rust" "$mode/714/rust"
    cp base/status.csv "$mode/"
    (
        cd "$mode/714/forest/runs"
        if [[ $mode != observed ]]; then touch "$mode"; fi
        "$work/src/wepp_hill" < p114.run > ../log
        grep -q 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' ../log
    )
    python3 -B "$pkg/compare.py" "$mode" --only 714
    echo "$mode"
    grep -E '^ *(RETIRE|FALLBACK|ENTER|LEAVE|WATER) ' "$mode/714/forest/log"
    awk '$1==1 && $2==39 && $3==1996 {print "1996/039 runoff (mm)",$6}' "$mode/714/forest/output/H114.wat.dat"
    grep '^714,runoff_mm,' "$mode/metrics.csv"
done
for field in wat element; do
    cmp "recover/714/forest/output/H114.$field.dat" "retain/714/forest/output/H114.$field.dat"
    cmp "base/714/forest/output/H114.$field.dat" "observed/714/forest/output/H114.$field.dat"
done

# Give the Rust production functions the native flag, depth, ice and heat fluxes.
export P114_LOG="$work/observed/714/forest/log"
awk '
    $1=="FALLBACK" { if (++n==1 && ($2!=1986 || $3!=16)) exit 1 }
    $1=="LEAVE" && $4==1 {
        if ($5!=4.99999989e-3 || $6!=2 || !($7>0 && $7<$5) || $8<=0) exit 1
        count++
    }
    END { if (n!=5 || count!=2) exit 1 }
' "$P114_LOG"
(
    cd base/714/rust/runs
    for day in 36 39; do
        "$work/target/release/wepp-forest-rs" run p114.run --trace 11 "$day" \
            > "$work/trace.csv" 2> "$work/day$day.log"
        cmp ../daily.csv "$work/trace.csv"
    done
)
cd rs
cat >> src/continuous/frost.rs <<'RS'

#[test]
fn p114_front_from_native_cells() {
    let log = std::fs::read_to_string(std::env::var("P114_LOG").unwrap()).unwrap();
    let mut cases = Vec::new();
    for line in log.lines() {
        let mut words = line.split_whitespace();
        if words.next() != Some("ENTER") { continue; }
        let fields: Vec<f32> = words.map(|s| s.parse().unwrap()).collect();
        let &[year, day, hour, branch, top, bottom, depth, flag, thickness, ice] =
            fields.as_slice() else { panic!("{line}") };
        if hour != 1. { continue; }
        let cell = FrostFineLayerState {
            bottom_depth_m: 0.005, layer_index: 1, fine_layer_thickness_m: 0.005,
            fgfrst: flag, slfsd_m: thickness, slsic_m: ice, ..Default::default()
        };
        let front = Frost::derived_frost_depths_from_fine_state(&[cell]);
        let choose = |d| Frost::select_frost_branch(top, bottom, top + bottom, d);
        assert_eq!((flag, depth, branch), (2., 0., 0.));
        assert_eq!(choose(FrostDepthSummary::default()), branch);
        assert_eq!(front.frdp, thickness);
        assert_eq!(choose(front), 4.);
        println!("{year}/{day} front={} m, retired branch={branch}, active branch=4", front.frdp);
        cases.push((year, day));
    }
    assert_eq!(cases, [(1986., 16.), (1996., 36.)]);
}
RS
cargo test --release --locked --lib p114_front_from_native_cells -- --nocapture
