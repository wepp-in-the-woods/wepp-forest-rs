#!/usr/bin/env bash
# Isolate the daily reference-flow effect with exactly matched early inflows.
set -euo pipefail
out=$(realpath "${1:?new scratch directory}")
mkdir "$out"
git archive aefa586387a79ae64a8b5d00c98b5e12cb9e210e Cargo.toml Cargo.lock src third_party examples tests |
    tar -x -C "$out"
cd "$out"
cat >> src/channel_confluence_tests.rs <<'RS'

#[test]
fn review_late_pulse() {
    for last in [0., 1200.] {
        let mut h: [Hill; 3] = std::array::from_fn(|_| Hill::default());
        let mut amounts = Box::new([[0.; 6]; N]);
        amounts[0][0] = 600.;
        amounts[N-1][0] = last;
        h[2].surface = 600. + last as f32;
        h[2].intervals = Some(amounts);
        let grid = Sources::new(&h, &[], SourceSampling::Point).unwrap();
        assert_eq!(grid.amounts[0], 600.);
        assert!(grid.amounts[1..N-1].iter().all(|&x| x == 0.));
        let mut reach = Reach::default();
        let (out, vol, _) = reach.route(&grand_lake(), &h, 0., 0.).unwrap();
        eprintln!("last_m3={last} ref_m3_s={} q_0010_m3_s={} out_m3={vol} closing_m3={}",
                  reach.prev_ref, out[1], reach.storage);
    }
}
RS
WEPP_MC_TRACE=1 cargo test --locked --bin wepp-forest-rs review_late_pulse -- --nocapture
