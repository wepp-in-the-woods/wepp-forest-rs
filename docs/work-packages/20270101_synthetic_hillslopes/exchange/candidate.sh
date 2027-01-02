#!/bin/bash
# Compare equal-width, connected hillsides. Leave single elements alone.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
mapfile -t support < "$here/../i0/support.txt"
work=$(realpath "$1")
mkdir "$work/candidate"
git archive 1872d0741c40138299178bd1e1627f0c7bbb04ce Cargo.toml Cargo.lock src third_party examples "${support[@]}" | tar xf - -C "$work/candidate"
cd "$work/candidate"
cargo build --release --locked --offline
cp target/release/wepp-forest-rs "$work/hour"
sed -i 's/d6::Line::new(planes.len(), variable_width)/d6::Line::new(planes.len(), variable_width || planes.len() > 1)/' src/continuous/driver.rs
grep -Fq 'variable_width || planes.len() > 1' src/continuous/driver.rs
cargo build --release --locked --offline
cp target/release/wepp-forest-rs "$work/adaptive"
sed -i 's/pub fn active(\&self, hour: usize)/pub fn active(\&self, _hour: usize)/;s/self.0.get() \& (1 << hour) != 0/true/' src/continuous/d6.rs
cargo build --release --locked --offline
cp target/release/wepp-forest-rs "$work/ten"
