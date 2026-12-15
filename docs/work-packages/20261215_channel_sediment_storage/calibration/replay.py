"""Replay the training winner with automatic selection and extra reach reporting."""

import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
work = Path(sys.argv[1]).resolve()
case = (work / "best").read_text().strip()
src = work / case
ref = src / "out"
root = work / "verify_selected"
runs = root / "runs"
out = root / "out"
if not (root / "completed").exists():
    runs.mkdir(parents=True)
    (root / "output").symlink_to((src / "output").resolve())
    (root / "case").write_text(case)
    for path in (src / "runs").iterdir():
        if path.name != "chan.inp":
            (runs / path.name).symlink_to(path.resolve())
    (runs / "chan.inp").write_text("1 600\n0\n4\n892 600 605 674\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
    subprocess.run(
        [work / "model", "watershed", runs / "pw0.run.toml", out, "--threads", "6"],
        check=True,
        env=env,
    )
    (root / "completed").touch()
assert (root / "case").read_text() == case
for name in ("sediment_steps.csv", "sediment_budget.csv"):
    assert (ref / name).read_bytes() == (out / name).read_bytes()
for name in ("chan.out", "chanwb.out", "water_events.csv", "bed_storage.csv"):
    lines = (out / name).read_bytes().splitlines(keepends=True)
    sep = b"," if name.endswith(".csv") else None
    assert (ref / name).read_bytes() == lines[0] + b"".join(
        row for row in lines[1:] if row.split(sep)[2] in (b"892", b"0")
    )
data = pd.read_csv(out / "bed_storage.csv", float_precision="round_trip")
prior = pd.read_csv(here.parent / "footprint.csv").set_index("element")
rows = []
for el in [600, 605, 674]:
    group = data[data.element == el]
    assert len(group) == 4749 * 5
    m = group.groupby(["year", "day"]).sum()
    stock = m.closing_hill_kg + m.closing_channel_kg
    close = stock.iloc[-1]
    area = prior.loc[el, "footprint_m2"]
    density = 96 * 0.45359237 / 0.3048**3
    np.testing.assert_allclose(
        (
            m.in_hill_kg
            + m.in_channel_kg
            + m.fresh_kg
            - m.out_hill_kg
            - m.out_channel_kg
        ).sum(),
        close,
        rtol=4749 * 16 * np.finfo(float).eps,
    )
    rows.append(
        {
            "element": el,
            "mapped_m2": area,
            "prior_mm": prior.loc[el, "equivalent_mm"],
            "selected_mm": close * 1000 / (area * density),
            "max_mm": stock.max() * 1000 / (area * density),
            "closing_hill_t": m.closing_hill_kg.iloc[-1] / 1000,
            "closing_channel_t": m.closing_channel_kg.iloc[-1] / 1000,
        }
    )
a = pd.DataFrame(rows)
a.to_csv(here / "reaches.csv", index=False, float_format="%.12g")
print(a.to_string(index=False))
