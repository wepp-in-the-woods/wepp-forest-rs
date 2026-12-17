#!/usr/bin/env bash
# Pass the output of grand_lake.py from the unmodified parent and a new trace directory.
set -euo pipefail
revision=0a4eebb43e1cef980f8bd1630806c362c2eaa514
parent=$(realpath "${1:?expected parent replay directory}")
mkdir "${2:?expected new trace directory}"
logs=$(realpath "$2")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive "$revision" | tar -x -C "$work"
cd "$work"

python3 - <<'PY'
from pathlib import Path

def before(file, marker, probe):
    path = Path("src") / file
    text = path.read_text()
    assert text.count(marker) == 1
    path.write_text(text.replace(marker, probe + marker))

before("pass_store.rs", "    #[test]\n    fn moving_the_date_cut_preserves_both_inlet_hours()", """
    #[test]
    fn mr10_class_clock() {
        // One kg in one cubic metre per hour. Use first and fifth class indices.
        for (start, fine, coarse) in [(22, 1., 1.), (23, 1., 0.), (0, 0., 1.)] {
            let mut e = paired_event();
            let count = if fine * coarse > 0. { 2 } else { 1 };
            e.runoff_volume_m3 = count as f64;
            e.duration_seconds = 3600. * count as f64;
            e.peak_runoff_m3_s = 1. / 3600.;
            e.total_detachment_kg = count as f64;
            e.total_deposition_kg = 0.;
            e.particle_flow_fraction = vec![fine, 0., 0., 0., coarse];
            for f in &mut e.particle_flow_fraction { *f /= count as f64; }
            e.sediment_concentration_kg_m3 = e.particle_flow_fraction.clone();
            e.hourly_runoff_volume_m3[start..start+count].fill(1.);
            e.hourly_sediment_mass_kg[start..start+count].fill(1.);
            let record = HbpLatestEventState::EventPayload(e);
            let (_, h) = HillDay::decode(&record).unwrap();
            let weights = source_weights(&record, SedimentMode::Hourly).unwrap();
            for i in start..start+count {
                // Hour integral of the local allocation in channel_interval::route.
                println!("class clock {count} hour(s), slot {}, kg {:?}", i+1,
                         h.classes.map(|v| v * weights[i]));
            }
        }
    }

""")
before("channel.rs", "    #[test]\n    fn hourly_pass_spreads_only_within_each_clock_hour()", """
    #[test]
    fn mr11_return_clock() {
        for slot in [0, 23] {
            let mut pulse = [0.; 24];
            pulse[slot] = 36.;
            let paired = Hill { hourly: Some(Box::new(pulse)), ..Default::default() };
            let mut weights = [0.; 24];
            weights[slot] = 1.;
            let src = Hill { sources: Some(Box::new(wepp_forest_rs::pass_day::ForestSources {
                return_volume: 36., weights, ..Default::default()
            })), ..Default::default() };
            for (path, h) in [("paired", paired), ("SRC3", src)] {
                let mut q = [0.; N+1];
                h.distribute(36., 1, &mut q, SourceSampling::Point).unwrap();
                let wet: Vec<_> = (1..=N).filter(|i| q[*i] > 0.).collect();
                println!("return {path} slot {}, steps {wet:?}, {} m3", slot+1,
                         q[1..].iter().sum::<f32>() * DT);
            }
        }
    }

""")
before("channel.rs", "        out[0] = q0.max(0.);", """
        let mut skipped = 0.;
        let mut skipped_steps = 0;
""")
before("channel.rs", "                continue;\n            }\n            let c4 =", """
                if lateral < 0. {
                    skipped += f64::from(lateral) * f64::from(g.length) * f64::from(DT);
                    skipped_steps += 1;
                }
""")
before("channel.rs", "        self.nodes = nodes;", """
        // These two fixtures have one reach and no upstream channels.
        let rectangle = |x: &Rates| x[1..].iter().copied().map(f64::from).sum::<f64>() * f64::from(DT);
        let edge = |x: &Rates| (f64::from(x[N]) - f64::from(x[0])) * f64::from(DT) / 2.;
        eprintln!("GRID,{skipped_steps},{skipped},{},{},{},{},{},{},{},{},{},{},{},{}",
            top[0], top[N], side[0], side[N], rectangle(&top), rectangle(&side),
            edge(&top), edge(&side), local, loss, volume, self.storage - initial);
""")
before("channel_interval.rs", "            steps.load[i] = step.export_by_class_kg;", """
            if input.iter().sum::<f64>() > 0. {
                eprintln!("LOAD,{},{},{},{},{},{},{}", (i+1)*DT as usize, q,
                    input.iter().sum::<f64>(), step.exchange.det.iter().sum::<f64>(),
                    step.exchange.release.iter().sum::<f64>(), step.exchange.dep.iter().sum::<f64>(),
                    step.export_by_class_kg.iter().sum::<f64>());
            }
""")
PY
cargo test --quiet --locked --bin wepp-forest-rs mr1 -- --nocapture --test-threads=1
cargo build --quiet --locked --bin wepp-forest-rs
for case in first midnight; do
    out="$logs/$case"
    target/debug/wepp-forest-rs watershed "$parent/$case/pw0.run.toml" "$out" --threads 1 2>"$logs/$case.log"
    cmp "$out/sediment_budget.csv" "$parent/$case/default/sediment_budget.csv"
    cmp "$out/sediment_steps.csv" "$parent/$case/default/sediment_steps.csv"
    echo 'day,skipped_steps,skipped_m3,top0,top144,side0,side144,head_m3,side_m3,head_edge_m3,side_edge_m3,local_m3,loss_m3,outlet_m3,delta_store_m3' > "$out/grid.csv"
    echo 'day,end_s,mean_m3_s,input_kg,det_kg,release_kg,dep_kg,outlet_kg' > "$out/load.csv"
    awk -F, -v dir="$out" 'BEGIN {OFS=","} /^GRID,/ { $1=++day; print >> (dir "/grid.csv") }
        /^LOAD,/ { $1=day; print >> (dir "/load.csv") } END {if (day != 365) exit 1}' "$logs/$case.log"
done

python3 - "$logs" <<'PY'
import csv
import math
from pathlib import Path
import sys

for case in ("first", "midnight"):
    folder = Path(sys.argv[1]) / case
    totals = []
    with (folder / "grid.csv").open() as grid, (folder / "sediment_budget.csv").open() as budget:
        for g, b in zip(csv.DictReader(grid), csv.DictReader(budget), strict=True):
            assert g["day"] == b["day"]
            edge = float(g["head_edge_m3"]) + float(g["side_edge_m3"])
            skipped = float(g["skipped_m3"])
            residual = float(b["water_residual_m3"])
            totals.append((residual, edge, skipped, residual - edge - skipped))
            if int(g["skipped_steps"]) or int(g["day"]) in ([1] if case == "first" else [59, 60]):
                print(case, g["day"], "skipped steps", g["skipped_steps"],
                      "residual, edge, skipped, remainder m3", totals[-1])
    print(case, "annual m3", [math.fsum(col) for col in zip(*totals)])
PY
