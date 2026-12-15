"""Localize width sensitivity on the largest off-window pulse affected at 50 Pa."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from route import HERE

work = Path(sys.argv[1]).resolve()
build = work / "observer"
root = work / "october"
root.mkdir()
out = work / "report"
trials = (work / "daily_selection.txt").read_text().splitlines()
source = build / "src/channel.rs"
original = source.read_text()
pattern = "if year == 1987 && j == 121 {"
assert original.count(pattern) == 1
source.write_text(original.replace(pattern, "if year == 1991 && j == 298 {"))
try:
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=build, check=True)
    binary = root / "binary"
    binary.write_bytes((build / "target/release/wepp-forest-rs").read_bytes())
    binary.chmod(0o755)
finally:
    source.write_text(original)

headers = pd.read_csv(out / "may1.csv", nrows=0).columns[1:-1]
areas = pd.read_csv(HERE.parent / "20261214_blackwood_widths/blackwood_widths.csv")
dates = pd.date_range("1980", "1992-12-31")
d = pd.read_csv(work / "inputs.csv", index_col=0, parse_dates=["date"])
passes = pd.read_csv(work / "bw.csv")
bare = pd.read_csv(out / "hills.csv").query("cover=='bare'")
assert len(bare) == 5
for hill in sorted(bare.hill):
    a = passes[passes.hill == hill].copy()
    a.index = pd.to_datetime(a.year.astype(str) + a.j.astype(str).str.zfill(3), format="%Y%j")
    d[f"H{hill}_kg"] = a.sediment.reindex(dates, fill_value=0)
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}


def run(pair):
    mode, trial = pair
    src = work / mode / trial
    dest = root / (mode + "_" + trial)
    dest.mkdir()
    with (dest / "budget").open("wb") as budget, (dest / "sample").open("wb") as sample:
        subprocess.run(
            [binary, "watershed", src / "runs/pw0.run", dest / "routed", "--threads", "3"],
            stdout=budget,
            stderr=sample,
            env=env,
            check=True,
        )
    subprocess.run(["diff", "-rq", src / "routed", dest / "routed"], check=True)
    a = pd.read_csv(dest / "sample", names=headers).sort_values("element")
    np.testing.assert_array_equal(a.element, areas.wepp_id)
    col = "archived_wepp_m" if mode == "daily" else "rebuilt_wepp_m"
    a["input_width_m"] = areas[col].values
    net = pd.read_csv(
        dest / "budget",
        names=["year", "j", "detach_kg", "deposit_kg", "transfer_kg", "export_kg", "min_depth_ft"],
    )
    net.index = dates
    np.testing.assert_array_equal(net.year, dates.year)
    np.testing.assert_array_equal(net.j, dates.dayofyear)
    day = net.loc["1991-10-25"]
    np.testing.assert_allclose(
        [a.detached_kg.sum(), a.deposited_kg.sum()], [day.detach_kg, day.deposit_kg], rtol=1e-12
    )
    water = pd.read_csv(dest / "routed/water_events.csv")
    net["volume_m3"] = water.volume_m3.values
    net["peak_m3_s"] = water.peak_m3_s.values
    net = net.join(d).loc["1991-10-24":"1991-10-27"].rename_axis("date").reset_index()
    for frame in (a, net):
        frame.insert(0, "trial", trial)
        frame.insert(0, "geometry", mode)
    return a, net


with ThreadPoolExecutor(4) as pool:
    results = list(pool.map(run, [(mode, t) for mode in ("daily", "widths") for t in trials]))
for name, frames in zip(["oct25", "october"], zip(*results)):
    pd.concat(frames).to_csv(out / (name + ".csv"), index=False, float_format="%.12g")
