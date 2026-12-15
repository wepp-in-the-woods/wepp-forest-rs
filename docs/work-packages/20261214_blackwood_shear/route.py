"""Change just the paired critical shear fields, preserving all 586 passes."""

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

src, work = (Path(p).resolve() for p in sys.argv[1:])
here = Path(__file__).resolve().parent
widths = here.parent / "20261214_blackwood_widths"
binary = here.parents[2] / "target/release/wepp-forest-rs"
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
w = pd.read_csv(widths / "blackwood_widths.csv", index_col="wepp_id")
reaches = pd.read_csv(widths / "reaches.csv").query("pa==19").set_index("element")
assert np.array_equal(w.index, np.arange(587, 893)) and w.index.equals(reaches.index)
lines = (src / "runs/pw0.slp").read_bytes().splitlines()
assert np.array_equal(
    [float(line.split()[1]) for line in lines[2::3]], w.rebuilt_wepp_m
)
assert np.array_equal(
    [float(line.split()[1]) for line in lines[3::3]], reaches.length_m
)
assert len(list((src / "output").glob("H*.hbp"))) == 586
reference = 19.0
levels = w[["strahler_order", "fixed_areaup_m2"]].copy()
levels["length_m"] = reaches.length_m
levels["uniform"] = reference
for family, x in [("order", w.strahler_order), ("area", np.log(w.fixed_areaup_m2))]:
    scaled = (x - x.min()) / (x.max() - x.min())
    # Positive gradients spanning a quarter, half and full decade.
    for size, power in [("quarter", 0.25), ("half", 0.5), ("full", 1.0)]:
        weights = 10 ** (power * scaled)
        levels[f"{family}_{size}"] = (
            reference * weights / np.average(weights, weights=levels.length_m)
        )
    # Retain the 19 Pa headwater value and reach the upper end of the earlier grid.
    anchored = reference * (50 / reference) ** scaled
    levels[f"{family}_anchored"] = anchored
    levels[f"control_{family}"] = np.average(anchored, weights=levels.length_m)
levels.to_csv(work / "coefficients.csv", float_format="%.16g")


def run(name):
    dest = work / name
    runs = dest / "runs"
    runs.mkdir(parents=True)
    (dest / "output").symlink_to(src / "output", target_is_directory=True)
    for p in (src / "runs").iterdir():
        path = runs / p.name
        if p.name not in ("pw0.chn", "pw0.sol"):
            path.symlink_to(p)
            continue
        body = p.read_bytes().splitlines(keepends=True)
        first, step, k = (12, 10, 2) if p.suffix == ".chn" else (3, 3, 7)
        indices = [i for i in range(first, len(body), step) if body[i].strip()]
        for i, value in zip(indices, levels[name], strict=True):
            fields = list(re.finditer(rb"\S+", body[i]))
            t = fields[k]
            assert float(t[0]) == reference and float(fields[k - 1][0]) == 1e-6
            if name != "uniform":
                body[i] = (
                    body[i][: t.start()] + f"{value:.16g}".encode() + body[i][t.end() :]
                )
        path.write_bytes(b"".join(body))
    with (dest / "log").open("wb") as log:
        subprocess.run(
            [
                binary,
                "watershed",
                runs / "pw0.run",
                dest / "routed",
                "--threads",
                "5",
                "--forest-sources",
            ],
            stderr=log,
            env=env,
            check=True,
        )
    for f in ["chan.out", "chanwb.out"]:
        assert (dest / "routed" / f).read_bytes() == (src / "routed" / f).read_bytes()
    if name == "uniform":
        assert (dest / "routed/water_events.csv").read_bytes() == (
            src / "routed/water_events.csv"
        ).read_bytes()
    print(name, "complete", flush=True)


with ThreadPoolExecutor(11) as pool:
    list(pool.map(run, levels.columns[3:]))
