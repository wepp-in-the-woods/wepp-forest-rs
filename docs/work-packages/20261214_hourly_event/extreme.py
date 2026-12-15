"""Replay P395 and perturb only toe rill erodibility. Preserve every earlier date."""

import io
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

work, binary, archive = (Path(p).resolve() for p in sys.argv[1:4])
runs = archive / "1143/runs"
test = work / "toe_kr"
shutil.copytree(runs, test)
soil = test / "p395.sol"
original = soil.read_text()
assert original.count("0.0055") == 1
soil.write_text(original.replace("0.0055", "8e-05"))
rows = []
for label, folder in [("input", runs), ("low_kr", test)]:
    p = subprocess.run(
        [binary, "run", "p395.run", "--trace", "6", "352"],
        cwd=folder,
        check=True,
        capture_output=True,
        text=True,
    )
    x = pd.read_csv(io.StringIO(p.stdout), float_precision="round_trip")
    if folder == runs:
        ref = x
    else:
        pd.testing.assert_frame_equal(
            ref.drop(columns="sed_leave_kg_m"),
            x.drop(columns="sed_leave_kg_m"),
            check_exact=True,
        )
    event = x.query("simulation_year==6 and julian_day==352")
    print(
        label,
        event.iloc[-1][["runoff_mm", "peak_mm_h", "sed_leave_kg_m"]].to_dict(),
        x[x.ofe == 5].sed_leave_kg_m.sum(),
    )
    previous = {}
    previous_q = {}
    ofe = 0
    h = 25
    for line in p.stderr.splitlines():
        if not line.startswith("hour="):
            continue
        row = {a: float(b) for a, b in (word.split("=") for word in line.split())}
        if row["hour"] <= h:
            ofe += 1
        h = row["hour"]
        assert row["in_kg_m"] == previous.get((ofe - 1, h), 0)
        assert row["qin_m2_s"] == previous_q.get((ofe - 1, h), 0)
        previous[ofe, h] = row["out_kg_m"]
        previous_q[ofe, h] = row["qout_m2_s"]
        err = (row["out_kg_m"] - row["in_kg_m"]) * 107.5 - row["det_kg"] + row["dep_kg"]
        scale = (
            107.5 * (row["out_kg_m"] + row["in_kg_m"]) + row["det_kg"] + row["dep_kg"]
        )
        assert abs(err) <= 128 * np.finfo(float).eps * scale
        rows.append(dict(run=label, ofe=ofe, **row))
    assert ofe == 5
    assert np.allclose(
        event.sed_leave_kg_m,
        pd.DataFrame(rows).query("run==@label").groupby("ofe").out_kg_m.sum(),
        rtol=24 * np.finfo(float).eps,
        atol=0.0,
    )
pd.DataFrame(rows).to_csv(work / "extreme.csv", index=False, float_format="%.15g")
