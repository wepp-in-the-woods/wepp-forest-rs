#!/usr/bin/env bash
# From wepp-forest-rs. Give a new directory and Forest checkout with the package.
set -euo pipefail
work=$(realpath -m "${1:?supply a new directory}")
forest=$(realpath "${2:?supply the Forest clone}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
pkg=docs/work-packages/20261213_uniform_melt
git -C "$forest" archive c90c26ec82779f10a095ef4ed14d77b2b4cfffe0 src "$pkg" | tar -xC "$work"
mkdir "$work/rs"
git archive e8f83ed9195925800641a526d2488a8a640c3519 Cargo.lock Cargo.toml src examples third_party | tar -xC "$work/rs"
cd "$work"
# Print the production probe's wet hours and fitted intervals. Case 3
# uses the IRS length scale specific to Forest. Case 2 covers unit scale.
sed -i '/^        call disag(scale)/a\        if(k.ne.3)then\n          write(*,*) "HOURS",hrmlt(:,1)\n          write(*,*) "PAIR",((/timem(j+1),intsty(j)/),\n     1      j=1,ninten(1)-1)\n        endif' "$pkg/probe.for"
bash "$pkg/probe.sh" src >native.log
cat >rs/examples/paired.rs <<'RS'
fn main() {
    for row in std::io::stdin().lines() {
        let values: Vec<f32> = row.unwrap().split_whitespace().skip(1)
            .map(|x| x.parse().unwrap()).collect();
        let hours: [f32; 24] = values.try_into().unwrap();
        print!("PAIR");
        for (end, rate) in wepp_forest_rs::event::melt_shape(&hours).unwrap() {
            print!(" {end} {rate}");
        }
        println!();
    }
}
RS
export CARGO_TARGET_DIR="$work/target"
cargo build --release --locked --manifest-path rs/Cargo.toml --example paired
grep '^ HOURS' native.log | target/release/examples/paired >rust.log
python3 - <<'PY'
from pathlib import Path
from struct import pack

def pairs(path):
    lines = Path(path).read_text().splitlines()
    return [[pack('f', float(v)) for v in t[1:]]
            for t in map(str.split, lines) if t and t[0] == 'PAIR']

native = pairs('native.log')
assert len(native) == 8 and all(len(r) == 20 for r in native)
assert native == pairs('rust.log')
print('All 80 interval endpoints and rates match at single precision.')
PY
