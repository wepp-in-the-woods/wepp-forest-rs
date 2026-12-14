#!/usr/bin/env bash
# From wepp-forest-rs, with a new scratch directory and a Forest clone.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?supply a new scratch directory}")
forest=$(realpath "${2:?supply a Forest clone}")
mkdir "$work"
mkdir "$work/rs"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
export CARGO_TARGET_DIR="$work/rs/target"
git -C "$forest" archive 91c023ad6ac7fec68bba031b34d6b56067dd1e6f src fpm-src | tar -xC "$work"
git archive e614162089edaa923ca263a618b964da5c0a0822 Cargo.lock Cargo.toml src examples third_party docs/work-packages | tar -xC "$work/rs"
(
    cd "$work/src"
    gfortran -std=legacy -O2 -fcheck=all -ffpe-trap=invalid,zero,overflow \
        -finit-local-zero -fno-align-commons -mcmodel=medium -no-pie -I. \
        "$pkg/palouse.for" {mlttp,mltbtm,locate,wepp_observe}.for -o ../probe
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../clean
    patch --fuzz=0 -p2 <"$pkg/palouse_native.diff"
    make -j12 wepp_hill
) >"$work/build.log" 2>&1
(
    cd "$work/rs"
    cargo build --release --locked --bin wepp-forest-rs
    cp target/release/wepp-forest-rs ../rust
    # Call the private production routine with the native probe's energy.
    sed -i '/^mod tests {$/r /dev/stdin' src/continuous/frost.rs <<'RS'
    #[test]
    fn palouse_matched() {
        let rows = std::fs::read_to_string(std::env::var("PROBES").unwrap()).unwrap();
        for line in rows.lines() {
            let v: Vec<f32> = line.split_whitespace().map(|s| s.parse().unwrap()).collect();
            let mut cells = [FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                slfsd_m: v[1],
                slsic_m: v[2],
                slsw_theta: v[3],
                fgfrst: if v[1] < 0.01 { 2. } else { 1. },
                ..Default::default()
            }];
            let mut held = 0.;
            Frost::thaw_front(&mut cells, &mut [FrostLayerExchangeState::default()],
                &[thaw_test_layer()], 0, v[4], v[0] == 1., &mut held);
            let c = &cells[0];
            assert_eq!([c.slfsd_m, c.slsic_m, c.slsw_theta, held], v[5..], "{line}");
        }
    }
RS
    export PROBES="$work/probes"
    python3 -B "$pkg/palouse_check.py" "$work" probes | tee "$work/probe.log"
    cargo test --locked --lib palouse_matched >"$work/matched.log"
    grep -q "1 passed" "$work/matched.log"
    patch --fuzz=0 -p1 <"$pkg/palouse_rust.diff"
    cargo build --release --locked --bin wepp-forest-rs
) >>"$work/build.log" 2>&1
python3 -B "$pkg/run.py" "$work/base" "$work/clean" "$work/clean" "$work/rust" --only 1596
(
    cd "$work/base/1596/rust/runs"
    "$CARGO_TARGET_DIR/release/wepp-forest-rs" run p2.run --trace 19 28 >"$work/daily" 2>"$work/trace"
    cmp ../daily.csv "$work/daily"
)
for lane in observe control; do
    dir="$work/$lane/1596"
    mkdir -p "$dir"
    cp "$work/base/status.csv" "$work/$lane/"
    ln -s "$work/base/1596/rust" "$dir/rust"
    python3 -B tools/stage_hillslope.py palouse/223/p2.run "$dir/forest"
    (
        cd "$dir/forest/runs"
        if [[ $lane == control ]]; then touch advance; fi
        "$work/src/wepp_hill" <p2.run >../log
        grep -q 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' ../log
    )
    python3 -B "$pkg/compare.py" "$work/$lane" --only 1596
    grep -E '^1596,(runoff|soil_water_total)_mm,' "$work/$lane/metrics.csv"
done
for field in wat element; do
    cmp "$work/base/1596/forest/output/H2.$field.dat" "$work/observe/1596/forest/output/H2.$field.dat"
done
cat "$work/probe.log"
python3 -B "$pkg/palouse_check.py" "$work" replay
