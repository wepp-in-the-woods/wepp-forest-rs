#!/usr/bin/env bash
# Isolate the parent gates from runoff generation. Only the scratch tree is instrumented.
set -euo pipefail
revision=ca71bb1b785bf764b2f9aaa64400ecf22f463d22
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive "$revision" | tar -x -C "$work"
cd "$work"
python3 - <<'PY'
from pathlib import Path

def replace(path, old, new):
    s = path.read_text()
    assert s.count(old) == 1, old
    path.write_text(s.replace(old, new))

# Use a 10 m by 100 m plane. Supply the final OFE fluxes immediately
# before the admission decision. The clock and five fractions are fixtures.
replace(Path("examples/delicate-game/p1.slp"), "372.4 2493.9\n10 248.9", "10 2493.9\n10 100")
source = Path("src/continuous/mod.rs")
gate = "let event = hbp::surface_event(runoff);"
replace(source, gate, """
                    let _ = runoff;
                    assert_eq!(area, 1000.);
                    let (runoff, lateral_in, tile): (f32, f32, f32) = match julian {
                        1 => (0.0015, 0., 0.),
                        2 | 3 => (0.00075, 0., 0.),
                        4 => (0., 0.012, 0.),
                        5 | 6 => (0., 0.006, 0.),
                        7 | 8 => (0., 0.006, 0.002),
                        9 | 10 => (0.0015, 0.006, 0.),
                        11 => (0.001_f32.next_down(), 0., 0.),
                        12 => (0.001, 0., 0.),
                        13 => (0.001_f32.next_up(), 0., 0.),
                        14 => (0., 0.01_f32.next_down(), 0.),
                        15 => (0., 0.01, 0.),
                        16 => (0., 0.01_f32.next_up(), 0.),
                        _ => (0., 0., 0.),
                    };
                    let previous_base = 0.003_f32;
                    transfer.surface_volume = runoff * len;
                    transfer.lateral_volume = lateral_in;
                    transfer.tile_volume = tile;
                    let peak = runoff / 3600.;
                    let sediment = 2. * f64::from(transfer.surface_volume * width) / f64::from(width);
                    det = sediment * f64::from(width);
                    dep = 0.;
                    let slot = if julian == 3 { 0 } else { 23 };
                    let mut fixture_water = [0.; 24];
                    let mut fixture_load = [0.; 24];
                    fixture_water[slot] = f64::from(runoff);
                    fixture_load[slot] = sediment;
                    """ + gate)
replace(source, "let fractions = boundary.as_ref().map_or([0.; 5], |b| b.fractions);",
        "let fractions = [0.2; 5];")
replace(source, "let total: f64 = flow.water.iter().sum();",
        "let _ = flow; let total: f64 = fixture_water.iter().sum();")
replace(source, "let volumes = flow.water.map(", "let volumes = fixture_water.map(")
replace(source, "chain.exports().map(", "fixture_load.map(")

reader = Path("src/pass_boundary.rs")
marker = "let (year, day, surface, lateral, base, sediment) = match day {"
replace(reader, marker, """
                let ((_, j), decoded) = wepp_forest_rs::pass_day::HillDay::decode(&day)?;
                if j <= 17 {
                    let (lat, tile) = match &day {
                        hbp::HbpLatestEventState::EventPayload(e) =>
                            (e.subsurface_flow_volume_m3, e.tile_drainage_volume_m3),
                        hbp::HbpLatestEventState::NoEvent(e) =>
                            (e.subsurface_flow_volume_m3.unwrap_or(0.), e.tile_drainage_volume_m3.unwrap_or(0.)),
                    };
                    let wet = decoded.hourly.as_ref().and_then(|h| h.iter().position(|&v| v > 0.));
                    writeln!(out, "probe,{j},{},{lat},{tile},{},{},{},{}", decoded.surface, decoded.base,
                        decoded.classes.iter().sum::<f64>(), decoded.slow(), wet.map_or(0, |h| h+1))?;
                }
                """ + marker)
PY
# Fixture substitution leaves parts of the original erosion calculation unused.
cargo build --locked --quiet --bin wepp-forest-rs 2> build.log || { cat build.log >&2; exit 1; }
bin=target/debug/wepp-forest-rs
case_dir=examples/run-files
mkdir -p "$case_dir/output"
"$bin" write-pass "$case_dir/p1.run.toml" 1 > "$case_dir/output/H1.hbp"
echo 'day,surface_m3,lateral_m3,tile_m3,base_m3,sediment_kg,slow_m3,wet_slot'
"$bin" pass-boundary "$case_dir/pw0.run.toml" > "$work/read.csv"
sed -n 's/^probe,//p' "$work/read.csv" > "$work/observations.csv"
test "$(wc -l < "$work/observations.csv")" -eq 17
cat "$work/observations.csv"
