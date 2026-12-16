#!/usr/bin/env bash
# Probe the historical production channel path without editing the checkout.
set -euo pipefail
revision=e387b0249cec75b52715fd63e5f863bf98c1ffeb
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive "$revision" | tar -x -C "$work"
cd "$work"

python3 - <<'PY'
from pathlib import Path

path = Path("src/continuous/channel_water.rs")
source = path.read_text()
marker = "    #[test]\n    fn rain_and_snow_are_partitioned_before_combining_channel_flags()"
assert source.count(marker) == 1
test = """
    #[test]
    fn mr02_channel_parent() {
        for opening in [0., 0.02] {
            for temps in [[-0.5, -2.], [-2., -0.5]] {
                let (mut water, mut d) = channel_fixture();
                water.pack.depth = opening;
                water.pack.density = 100.;
                water.snow.rst = -1.;
                let mut weather = WeatherMemory::default();
                for (i, temp) in temps.into_iter().enumerate() {
                    d.day = (24 + i) as _;
                    d.mon = 1;
                    d.year = 1;
                    d.tmin = temp;
                    d.tmax = temp;
                    d.tdpt = temp;
                    d.vwind = 0.;
                    d.rad = 0.;
                    d.prcp = if i == 0 { 0.003 } else { 0. };
                    d.stmdur = if i == 0 { 10800. } else { 0. };
                    d.ip = if i == 0 { 1. } else { 0. };
                    d.timep = if i == 0 { 0.5 } else { 0. };
                    let initial = water.pack.swe();
                    let f = water.prepare(&d, 24 + i as u16, i == 0, &mut weather).unwrap();
                    println!("day {} temp {temp} C, opening {:.6}, liquid {:.6}, closing {:.6} mm",
                        d.day, initial * 1000., f.liquid * 1000., water.pack.swe() * 1000.);
                }
            }
        }
    }

"""
path.write_text(source.replace(marker, test + marker))
PY
cargo test --locked -p wepp-forest-rs --lib mr02_channel_parent -- --nocapture
