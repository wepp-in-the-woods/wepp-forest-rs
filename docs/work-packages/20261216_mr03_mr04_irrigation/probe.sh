#!/usr/bin/env bash
# Historical timing controls. Run from the repository root.
set -euo pipefail
revision=ef5db943f1d243d7bacbc524d52f3a1072f97678
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive "$revision" | tar -xf - -C "$work"
cd "$work"

cat >> src/continuous/hourly.rs <<'RS'

#[test]
fn mr03_tail_overlap_probe() {
    let tail = 0.006_f32;
    let duration = 3600_f32;
    for start in [82799., 82800., 82801., 84600., 86400., 86401.] {
        let today = f64::from((86400_f32 - start).clamp(0., duration))
            * f64::from(tail) / f64::from(duration);
        let actual = Partition::furrow(79200., 7200., duration, start, 0.004, tail)
            .map(|p| p.direct.iter().sum::<f64>() * 1000.);
        println!("start {start} s: D {actual:?} mm, overlap D {:.6} mm, D+1 {:.6} mm",
            today * 1000., (f64::from(tail) - today) * 1000.);
    }
}
RS
cargo test --quiet --locked --lib mr03_tail_overlap_probe -- --nocapture
