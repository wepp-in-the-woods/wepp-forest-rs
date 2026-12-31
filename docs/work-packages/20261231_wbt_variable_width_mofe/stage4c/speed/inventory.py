"""Freeze the stopped benchmark and bind the twelve decks used in the short study."""

import hashlib
import json
from pathlib import Path

import pandas as pd

from short import hills, x

here = Path(__file__).resolve().parent
profiles = json.loads((x / "profiles.json").read_bytes())
source = {(p["profile"], p["hill"]): p for p in profiles}
runs = []
for line in (x / "progress").read_text().splitlines():
    if " ok " not in line:
        continue
    _, arm, hill, _, cost = line.split()
    wall, user, kernel, kib = map(float, cost.split(","))
    i = int(hill)
    p = source[arm, i]
    runs.append(
        dict(
            geometry=arm,
            hill=i,
            ofes=p["ofes"],
            length_m=sum(p["length"]),
            max_rock=max(p["rock"]),
            wall_s=wall,
            cpu_s=user + kernel,
            peak_MiB=kib / 1024,
        )
    )
df = pd.DataFrame(runs).sort_values(["geometry", "hill"])
assert len(df) == 1224
df.to_csv(here / "stopped.csv", index=False, float_format="%.12g")
cpu = df.pivot(index="hill", columns="geometry", values="cpu_s").dropna()
for arm in ["g2", "equal"]:
    ratio = cpu[arm] / cpu.rect
    print(
        arm,
        len(cpu),
        cpu[arm].sum() / cpu.rect.sum(),
        (ratio > 1.5).sum(),
        ratio.max(),
        ratio.idxmax(),
    )
inputs = {}
for a in ["g2", "rect"]:
    for i in hills + [199, 432, 179]:
        for name, expected in source[a, i]["hashes"].items():
            f = Path(a) / str(i) / name
            assert hashlib.sha256((x / f).read_bytes()).hexdigest() == expected
            inputs[str(f)] = expected
(here / "decks.json").write_text(json.dumps(inputs, sort_keys=True, indent=2) + "\n")
