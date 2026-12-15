"""Aggregate full Blackwood history by reach without writing every step."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

study, work, output = (Path(x).resolve() for x in sys.argv[1:4])
root = Path(__file__).resolve().parents[3]
build = work / "sensitivity"
for name in ["channel_storage.rs", "channel.rs", "channel_capacity.rs"]:
    shutil.copyfile(root / "src" / name, build / "src" / name)
p = build / "src/channel_storage.rs"
s = p.read_text()


def patch(old, new):
    global s
    assert s.count(old) == 1
    s = s.replace(old, new)


patch(
    "    network: [Ledger; 5],",
    """    network: [Ledger; 5],
    reaches: std::collections::BTreeMap<(i32,usize),Ledger>,""",
)
patch(
    "            network: [Ledger::default(); 5],",
    """            network: [Ledger::default(); 5],
            reaches: Default::default(),""",
)
patch(
    "            let d = &mut self.network[k];",
    """
            let a=self.reaches.entry((element,k)).or_default();
            a.local+=r.local;
            a.incoming.add(r.incoming);
            a.fresh+=r.fresh;
            a.released.add(r.released);
            a.deposited.add(r.deposited);
            a.outgoing.add(r.outgoing);
            a.closing=r.closing;
            let d = &mut self.network[k];""",
)
patch(
    "        self.file.flush()",
    """
        for ((element,k),a) in std::mem::take(&mut self.reaches) {
            self.row(0,0,element,k,a)?;
        }
        self.file.flush()""",
)
p.write_text(s)
folder = work / "spatial"
env = dict(os.environ, CARGO_TARGET_DIR=str(build / "target"))
subprocess.run(
    ["cargo", "build", "--release", "--locked"], cwd=build, env=env, check=True
)
subprocess.run(
    [
        build / "target/release/wepp-forest-rs",
        "watershed",
        study / "black/runs/pw0.run",
        folder,
        "--threads",
        "8",
    ],
    check=True,
)
for f in (work / "mobile").iterdir():
    if f.name != "bed_storage.csv":
        assert f.read_bytes() == (folder / f.name).read_bytes()
d = pd.read_csv(folder / "bed_storage.csv", float_precision="round_trip")
z = d[d.year == 0].copy()
assert len(z) == 306 * 5
assert not z.duplicated(["element", "class"]).any()
tol = 4749 * 16 * np.finfo(float).eps
for origin in ("hill", "channel"):
    left = z["in_" + origin + "_kg"] + (z.fresh_kg if origin == "channel" else 0.0)
    right = z["closing_" + origin + "_kg"] + z["out_" + origin + "_kg"]
    np.testing.assert_allclose(left, right, rtol=tol, atol=0.0)
    np.testing.assert_allclose(
        z["deposited_" + origin + "_kg"],
        z["released_" + origin + "_kg"] + z["closing_" + origin + "_kg"],
        rtol=tol,
        atol=0.0,
    )
n = pd.read_csv(study / "report/black_network.csv")
z = z.drop(columns=["year", "day", "opening_hill_kg", "opening_channel_kg"]).merge(
    n, on="element", validate="many_to_one"
)
assert len(z) == 306 * 5
z.to_csv(output / "reaches.csv", index=False, float_format="%.12g")
z["coarse_kg"] = (z.closing_hill_kg + z.closing_channel_kg).where(z["class"] >= 4, 0.0)
cols = [
    "local_hill_kg",
    "fresh_kg",
    "deposited_hill_kg",
    "deposited_channel_kg",
    "released_hill_kg",
    "released_channel_kg",
    "closing_hill_kg",
    "closing_channel_kg",
    "coarse_kg",
]
orders = z.groupby("order")[cols].sum()
orders.insert(0, "reaches", n.groupby("order").size())
orders.to_csv(output / "orders.csv", float_format="%.12g")
print(orders.to_string())
