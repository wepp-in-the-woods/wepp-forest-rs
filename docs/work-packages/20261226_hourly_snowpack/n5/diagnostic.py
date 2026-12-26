"""Build a scratch-only convergence trial and routed hydrograph observer."""

import csv
import subprocess
from datetime import datetime
from pathlib import Path

from instrument import before, root

here = Path(__file__).resolve().parent

path = root / "third_party/openwepp/erosion/erosion_continuity.rs"
s = path.read_text()


def edit(old, new):
    global s
    assert s.count(old) == 1
    s = s.replace(old, new)


edit(
    "const MAX_HALVINGS: u32 = 2 * SWEEP_HALVINGS;",
    "const MAX_HALVINGS: u32 = 3 * SWEEP_HALVINGS;",
)
edit(
    "if level == SWEEP_HALVINGS {",
    "if level == SWEEP_HALVINGS || level == 2 * SWEEP_HALVINGS {",
)
edit(
    "    if flux_residual > WAVE1_FLUX_CLOSURE_REL_TOL * flux_gate_scale {",
    """    if grid.load.len() > 12801 {
        eprintln!("fine {} {} {} {}", grid.load.len()-1, flux_residual, flux_gate_scale, flux_residual/flux_gate_scale);
    }
    if flux_residual > WAVE1_FLUX_CLOSURE_REL_TOL * flux_gate_scale {""",
)
path.write_text(s)
with (here / "blocks.csv").open() as f:
    dates = {datetime.fromisoformat(row["start"]).date() for row in csv.DictReader(f)}
assert len(dates) == 10
keys = " | ".join(d.strftime("(%Y, %-j)") for d in sorted(dates))
before(
    "../channel.rs",
    "            let report = if let Some(tables) = &mut tables {",
    f"""            if channel_id == channels.len() && matches!((year,j), {keys}) {{
                println!("OUT {{year}} {{j}} {{:?}}", out);
            }}
""",
)
subprocess.run(["cargo", "build", "--release", "--locked"], cwd=root, check=True)
