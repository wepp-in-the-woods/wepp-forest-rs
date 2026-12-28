"""Translate VPD endpoints to H4, logging every use of mean dewpoint."""

import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import generate as gen
from prepare import digest

SPEC = (
    gen.SPEC.replace("linear_vpd_v1", "melodist_h4_v1")
    .replace("vpdmin_pa: {column: vpdmin, unit: hPa}", "rhmin_pct: rhmin")
    .replace("vpdmax_pa: {column: vpdmax, unit: hPa}", "rhmax_pct: rhmax")
)


def sat(t):
    return 611 * np.exp(17.3 * t / (237.3 + t))


def convert(path, root, reversed_days):
    name = path.name.split(".")[0]
    x = pd.read_parquet(path)
    low, high = sat(x.tmin), sat(x.tmax)
    cold = 100 * (1 - x.vpdmin * 100 / low)
    warm = 100 * (1 - x.vpdmax * 100 / high)
    swapped = x.date.isin(reversed_days.get(name, []))
    bad = swapped | (cold <= 0) | (warm <= 0) | (cold < warm)
    log = x.loc[
        bad, ["date", "ppt", "tmin", "tmax", "tdmean", "vpdmin", "vpdmax"]
    ].copy()
    log["file"] = name
    log["reversed_vpd"] = swapped[bad]
    log["cold_rh"] = cold[bad]
    log["warm_rh"] = warm[bad]
    e = sat(x.tdmean)
    x["rhmax"] = cold.where(~bad, (100 * e / low).clip(upper=100))
    x["rhmin"] = warm.where(~bad, (100 * e / high).clip(upper=100))
    x["td_used"] = bad
    assert ((x.rhmin > 0) & (x.rhmin <= x.rhmax) & (x.rhmax <= 100)).all()
    x.to_parquet(root / "inputs" / path.name, index=False)
    return log


def make(item):
    name, path, root, *_ = item
    manifest = gen.generate(item)
    manifest["input_sha256"] = digest(path)
    vpd = root.parent / "climate" / manifest["file"]
    h4 = root / "climate" / manifest["file"]
    if vpd.exists():
        same(vpd, h4)
    return manifest


def same(vpd, h4):
    a, b = [pq.read_table(file) for file in (vpd, h4)]
    for k in a.column_names[3:17] + ["source_observed"]:
        assert a[k].equals(b[k]), (vpd, k)


if __name__ == "__main__":
    weather = Path(sys.argv[1]).resolve()
    root = weather / "h4"
    (root / "inputs").mkdir(exist_ok=True, parents=True)
    (root / "climate").mkdir(exist_ok=True)
    if sys.argv[2] == "prepare":
        reverse = (
            pd.read_csv(weather / "reordered.csv", parse_dates=["date"])
            .groupby("file")
            .date.agg(list)
            .to_dict()
        )
        info = pd.concat(
            [
                convert(path, root, reverse)
                for path in sorted((weather / "inputs").glob("*.prn.parquet"))
            ]
        )
        info.to_csv(root / "td.csv", float_format="%.10g", index=False)
        print(len(info), (info.ppt > 0).sum(), info.reversed_vpd.sum(), info.ppt.sum())
    elif sys.argv[2] == "compare":
        files = list((root / "climate").glob("*.cli.parquet"))
        assert len(files) == 602
        for file in files:
            same(weather / "climate" / file.name, file)
        print("identical weather and storm fields", len(files))
    else:
        cli, forest = [Path(arg).resolve() for arg in sys.argv[2:4]]
        gen.SPEC = SPEC
        names = sys.argv[4:] or ["pw0"] + [f"p{i}" for i in range(1, 602)]
        jobs = [
            (name, root / f"inputs/{name}.prn.parquet", root, cli, forest)
            for name in names
        ]
        with ThreadPoolExecutor(4) as pool:
            rows = []
            for i, r in enumerate(pool.map(make, jobs)):
                rows.append(r)
                if i % 25 == 0:
                    print(i, r, flush=True)
        if len(rows) == 602:
            pd.DataFrame(rows).to_csv(
                root / "manifest.csv", float_format="%.10g", index=False
            )
            print(pd.DataFrame(rows).sum(numeric_only=True))
