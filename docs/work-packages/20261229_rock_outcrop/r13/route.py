"""Route verified HBP 3.0 against the frozen network and check the GW8 ledgers."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from reference import ev, here, ref, sha, x

exe = Path(os.environ["L"]) / "image/r9/forest"
assert (
    sha(exe)
    == json.loads((here.parent / "r12_refresh/inventory.json").read_bytes())[
        "inventory"
    ]["forest"]["sha256"]
)
case = sys.argv[1]
assert case in ("archive", "C", "F")
base = x / "network" / case
trial = base / "main"
runs = base / "runs"
out = trial / "output"
if not trial.exists():
    shutil.copytree(ref / "runs", runs)
    for p in runs.iterdir():
        assert sha(p) == sha(ref / "runs" / p.name)
    trial.mkdir()
    with (trial / "stderr").open("x") as err:
        subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "%e,%U,%S,%M",
                "-o",
                trial / "time",
                exe,
                "watershed",
                runs / "pw0.run.toml",
                out,
                "--threads",
                "10",
                "--pass-memory-mib",
                "4096",
            ],
            check=True,
            stderr=err,
        )
d, stats, _ = ev.check(out, runs, "Rule", case, 1.0, "2025-12-31")
stats.update(ev.source_budget(trial / "stderr", d))
assert np.isfinite(d.select_dtypes("number")).all().all()
assert (
    (
        d[
            [
                "q",
                "peak",
                "outlet_kg",
                "bed_kg",
                "closing_suspended_kg",
                "hills_kg",
                "detached_kg",
                "released_kg",
                "deposited_kg",
            ]
        ]
        >= 0
    )
    .all()
    .all()
)
stats.update(
    receipt=sha(base / "output/H.recharge.json"),
    cost=(trial / "time").read_text().strip(),
)
if case == "archive":

    def physical(p):
        return {str(f.relative_to(p)): sha(f) for f in p.rglob("*.parquet")}

    old = physical(ref / "f100/output")
    new = physical(out)
    stats["identical_parquets"] = len(old)
    assert old == new, set(old.items()) - set(new.items())
    prior = pd.read_csv(
        x / "A.daily.csv", index_col=0, parse_dates=True, float_precision="round_trip"
    )
    np.testing.assert_array_equal(d.to_numpy(), prior.to_numpy())
d.to_csv(x / f"{case}.daily.csv", index_label="date")
ev.save([stats], x / f"{case}.audit.csv")
print(case, stats["receipt"], stats["cost"])
