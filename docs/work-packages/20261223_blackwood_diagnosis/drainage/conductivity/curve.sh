#!/usr/bin/env bash
# Exploratory two-hillslope test only. Apply the fixed profile in a scratch archive.
set -euo pipefail
runs=$(realpath "$1")/P25/full/distributed/runs
dest=$(realpath "$2")/curve
mkdir -p "$dest/tree"
git archive 4587bff76786f90c2289cb1a80aa50fc3dafd5de Cargo.toml Cargo.lock src third_party examples |
    tar -x -C "$dest/tree"
cd "$dest/tree"
python3 -B - <<'PY'
from pathlib import Path
p = Path("src/continuous/soil.rs")
src = p.read_text()
anchor = '        let bed = profile.restrictive_layer.as_ref().filter(|b| b.slflag);'
assert src.count(anchor) == 1
src = src.replace(anchor, '''
        // Blackwood scratch comparison. Ks is in m/s and depth is in m.
        if DISTRIBUTED && !channel && hourly {
            let surface = 25.0 * f64::from(layers[0].ks);
            let deep = f64::from(layers.last().unwrap().ks);
            let length = 0.2_f64;
            let mut z = 0.0_f64;
            for l in &mut layers {
                let dz = f64::from(l.dz);
                let weight = (length / dz) * ((-z / length).exp() - (-(z + dz) / length).exp());
                l.lateral_k = (deep + (surface - deep) * weight) as f32;
                eprintln!("CURVE,{z},{dz},{},{}", l.ks, l.lateral_k);
                z += dz;
            }
        }
''' + anchor)
p.write_text(src)
PY
cargo build --release --locked -j 6
for h in 417 572; do
    target/release/wepp-forest-rs hillslopes "$dest/hills/$h" "$runs/p$h.run.toml" --threads 1 > "$dest/$h.log" 2>&1
done
