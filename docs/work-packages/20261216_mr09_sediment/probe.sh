#!/usr/bin/env bash
# Run from the repository root. Observe the MR-08 executable and its erosion inputs.
set -euo pipefail
revision=9662e481bfc7fadb0c5ffa53e74d57c9ad645009
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive "$revision" | tar -xf - -C "$work"
cd "$work"

# Add trace output only. Keep the production weather gate and all equations.
python3 - <<'PY'
from pathlib import Path

def insert(path, needle, trace):
    path = Path(path)
    src = path.read_text()
    assert src.count(needle) == 1, needle
    path.write_text(src.replace(needle, trace + needle))

insert("src/continuous/mod.rs", "                if irs_active {\n                    (state.rill_width_m, sediment, boundary)", """
                if trace == Some((year, julian)) {
                    eprintln!("MR09 ofe={} routed={} irs={} rill_m={} top_m={}",
                        index + 1, transfer.routed, irs_active, state.rill_width_m, state.top_width_m);
                }
""")
insert("src/continuous/erosion.rs", "            mass += export;\n            det += b.det;", """
            if trace {
                // Both fields in this fixture have identical 10 m widths.
                let kg = b.fractions.map(|f| export * plane.fwidth * f);
                eprintln!("MR09 hour={} erosion_in_m3={} in_kg={} out_kg={} classes_kg={kg:?}",
                    h + 1, entering * HOUR * plane.fwidth, incoming * plane.fwidth,
                    export * plane.fwidth);
            }
""")
insert("tests/timed_rain.rs", "            let pending = transit(trace);", """
            let a = row(&csv, &format!("1,1,{date},"));
            let b = row(&csv, &format!("2,1,{date},"));
            eprintln!("duration_s={duration} day={date} donor_m3={donor} accepted_m3={receiver} pending_m3={} receiver_out_mm={} sed_kg_m=[{}, {}]",
                transit(trace), b[15], a[17], b[17]);
            for line in trace.lines().filter(|s| s.starts_with("MR09 ") || s.starts_with("hour=")) {
                eprintln!("{line}");
            }
""")
PY
cargo test --locked --quiet --test timed_rain mr08_connected_dry_date -- --exact --nocapture
