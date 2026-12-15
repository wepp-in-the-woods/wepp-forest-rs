"""Replace M4's three passes with three independent copies of the real 3-OFE road."""

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

work, binary, road = (Path(p).resolve() for p in sys.argv[1:4])
dest = work / "road_route"
runs = dest / "runs"
shutil.copytree(work / "m4/runs", runs)
control = runs / "pw0.run"
# Retain M4 channel geometry and three-year length. Use the road calendar.
shutil.copyfile(road / "p1.cli", runs / "pw0.cli")
local = dest / "road"
shutil.copytree(road, local)
deck = local / "p1.run"
deck.write_text(deck.read_text().replace("p1.sol\n0\n16", "p1.sol\n0\n3"))
out = dest / "output"
subprocess.run(
    [binary, "hillslopes", out, "--write-pass", "1", deck, "2", deck, "3", deck],
    check=True,
)
subprocess.run([binary, "watershed", control, dest / "routed"], check=True)
for name in ("m4", "road_route"):
    df = pd.read_csv(work / name / "routed/water_events.csv")
    assert np.isfinite(df.to_numpy()).all()
    print(
        name,
        len(df),
        df.inlet_sediment_kg.sum(),
        df.outlet_sediment_kg.sum(),
        df.detached_kg.sum(),
        df.deposited_kg.sum(),
    )
p = pd.read_parquet(out / "interchange/H.pass.parquet")
p["mass"] = p.filter(like="sedcon").sum(axis=1) * p.runvol
sent = p.groupby("sim_day_index").mass.sum().to_numpy()
raw = df.inlet_sediment_kg.to_numpy()
assert len(raw) == len(sent) == 1096
assert np.allclose(
    raw,
    sent,
    rtol=32 * np.finfo("f").eps,
    atol=1e-9 * p.filter(like="sedcon").sum(axis=1).max() * 3,
)
print("Largest daily transfer error (kg)", np.abs(raw - sent).max())
