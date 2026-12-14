#!/usr/bin/env bash
# From the Rust root. Pass a new scratch directory and a Forest checkout.
set -euo pipefail
work=$(realpath -m "${1:?supply a new directory}")
forest=$(realpath "${2:?supply a Forest clone}")
mkdir "$work"
mkdir "$work/rs"
export PATH=/usr/bin:/bin:$PATH TMPDIR="$work" CARGO_TARGET_DIR="$work/target"
export PROBES="$work/pairs"
pkg=docs/work-packages/20261213_thaw_retreat
git -C "$forest" archive 6958d7bf3b133b2e38e9783665afc0282c170377 src "$pkg" | tar -xC "$work"
git archive b3aecd003c14cd513fb74fdb2223e9b3c346d1c2 Cargo.toml Cargo.lock src docs/work-packages third_party examples | tar -xC "$work/rs"
# Feed the native energy and initial stocks to the private Rust routine.
python3 -B - "$work" "$pkg" <<'PY'
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1])
sys.path.insert(0, str(root / sys.argv[2]))
from probe import cases, run

exe = root / 'probe'
if run(root / 'src', '-O2', exe):
    sys.exit('Native heat or storage check failed')
with (root / 'pairs').open('w') as output:
    for row in cases():
        state = subprocess.check_output([exe], input=' '.join(map(str, row)) + '\n', text=True)
        print(*row[:4], *row[5:], state.strip(), file=output)
PY
cd "$work/rs"
sed -i '/^mod tests {$/r /dev/stdin' src/continuous/frost.rs <<'RS'
    #[test]
    fn matched_retreat() {
        let rows = std::fs::read_to_string(std::env::var("PROBES").unwrap()).unwrap();
        for line in rows.lines() {
            let v: Vec<f32> = line.split_whitespace().map(|s| s.parse().unwrap()).collect();
            let mut cells = [FrostFineLayerState {
                layer_index: 1, fine_layer_thickness_m: 0.01, slfsd_m: v[1], slsic_m: v[2],
                slsw_theta: v[3], fgfrst: if v[1] < 0.01 { 2. } else { 1. }, ..Default::default()
            }];
            let mut held = v[4];
            let mut e = [FrostLayerExchangeState { nwfrzz_m:v[5], frozen_m:v[1], ..Default::default() }];
            Frost::thaw_front(&mut cells, &mut e, &[thaw_test_layer()], 0, v[6], v[0] == 1., &mut held);
            let c = &cells[0];
            assert_eq!([c.slfsd_m,c.slsic_m,c.slsw_theta,held,e[0].nwfrzz_m,e[0].frozen_m,c.fgfrst],v[7..],"{line}");
        }
    }
RS
cargo test --locked --lib matched_retreat >"$work/matched.log"
cat "$work/matched.log"
grep -q "1 passed" "$work/matched.log"
