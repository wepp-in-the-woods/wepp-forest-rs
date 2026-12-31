"""Compile tables. Weight water by hillslope area and aggregate sediment by mass."""

import gzip
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pulses import run as pulse_check
from reduce import autumn, one
from run import HERE, put, read


def save(df, name, out):
    if name in ["hours", "cells", "days", "events", "ofes"]:
        with gzip.GzipFile(
            filename=out / (name + ".csv.gz"), mode="wb", mtime=0, compresslevel=6
        ) as sink:
            put(df, sink)
    else:
        put(df, out / (name + ".csv"))


def compile_results(root, out):
    out.mkdir(parents=True, exist_ok=True)
    w = root / "experiment"
    cases = pd.read_csv(w / "results/cases.csv")
    ids = cases.hill.unique()
    assert len(ids) == 102 and len(cases) == 510
    save(cases, "cases", out)

    def gather(name):
        paths = [w / "cache" / str(i) / (name + ".pkl") for i in ids]
        return pd.concat(
            [pd.read_pickle(p) for p in paths if p.exists()], ignore_index=True
        )

    audit = gather("checks")
    assert len(audit) == 510 and (audit.arm == audit.run).sum() == 257
    timed = audit[audit.arm == audit.run][
        ["hill", "arm", "elapsed_s", "cpu_s", "rss_kib"]
    ]
    save(timed, "cost", out)
    save(audit.drop(columns=timed.columns[2:]), "checks", out)
    o = read("ofes")
    mode = o[
        [
            "hill",
            "ofe",
            "mode",
            "length_m",
            "mapped_rock",
            "slope_pct",
            "specialization",
        ]
    ]
    proxy = (
        pd.read_csv(HERE.parent / "r0/results/ofes.csv")
        .query("assigned==61825")
        .sat_mm.unique()
    )
    assert len(proxy) == 1
    geo = gather("ofes").merge(mode, on=["hill", "ofe"], validate="m:1")
    b = read("local_B").drop_duplicates(["hill", "ofe"])
    geo = geo.merge(b[["hill", "ofe", "capacity"]], on=["hill", "ofe"], validate="m:1")
    geo.loc[geo.arm.isin(["M", "D0", "D1"]) & (geo["mode"] == 61829), "capacity"] = (
        proxy[0]
    )
    geo.capacity *= geo.f
    assert len(geo) == 410 * 5 * 2
    cap = geo.drop_duplicates(["hill", "ofe", "arm"]).copy()
    cap["volume"] = cap.capacity * cap.area
    cap = cap.groupby(["hill", "arm"])[["volume", "area"]].sum()
    cap["capacity"] = cap.volume / cap.area
    means = gather("means").merge(cap[["capacity"]], on=["hill", "arm"], validate="1:1")
    events = gather("events")
    assert len(events) == 510 * 23
    ref = events.query('arm=="B"').merge(
        read("events"), on=["hill", "event"], validate="1:1"
    )
    assert len(ref) == 102 * 23
    for k in ["surface", "lateral", "recharge", "quick", "peak", "liquid", "et"]:
        np.testing.assert_allclose(
            ref[k], ref[k + "_B"], rtol=6 * np.finfo(np.float32).eps, atol=1e-5
        )
    for name, df in [
        ("means", means),
        ("events", events),
        ("ofes", geo),
        ("hours", gather("hours")),
        ("cells", gather("cells")),
        ("days", gather("days")),
    ]:
        save(df, name, out)
    armcols = ["hill", "arm"]
    measures = [
        "surface",
        "lateral",
        "quick",
        "recharge",
        "rock",
        "cut",
        "pore",
        "intake",
        "reinfil",
        "et",
        "generated",
        "sediment",
        "detachment",
        "deposition",
    ]
    rocks = o[o["mode"] == 61829].hill.unique()
    tallies = []
    for group, idx in [
        ("candidate", ["majority", "plurality"]),
        ("majority", ["majority"]),
        ("plurality", ["plurality"]),
        ("control", ["control"]),
        ("diagnostic", ["diagnostic"]),
        ("proxy", []),
    ]:
        sample = cases[cases.role.isin(idx) if idx else cases.hill.isin(rocks)]
        ann = means.merge(sample, on=armcols)
        ev = events.merge(sample, on=armcols)
        sums = (
            ev.groupby(armcols)[measures].sum().reset_index().merge(sample, on=armcols)
        )
        for period, d in [("annual", ann), ("autumn", sums), *ev.groupby("event")]:
            base = d[d.arm == "B"].set_index("hill").quick
            for a, r in d.groupby("arm", sort=False):
                area = r.area.sum()
                changes = r.quick.values - base.loc[r.hill].values
                row = {
                    "group": group,
                    "period": period,
                    "arm": a,
                    "hills": len(r),
                    "area": area,
                    "higher": sum(changes > 0),
                    "lower": sum(changes < 0),
                    "delta_equal": changes.mean(),
                    "delta_area": np.average(changes, weights=r.area),
                    "delta_m3": changes @ r.area / 1000,
                }
                for k in measures + [
                    "capacity",
                    "september",
                    "mean_swe",
                    "mean_ice",
                    "liquid",
                    "opening",
                    "closing",
                    "mineral",
                    "peak",
                ]:
                    if k in r:
                        row[k] = (
                            r[k].sum()
                            if k in ("sediment", "detachment", "deposition")
                            else np.average(r[k], weights=r.area)
                        )
                tallies.append(row)
    save(pd.DataFrame(tallies), "groups", out)
    assert len(autumn) == 23
    pulse_check(root, out)


if __name__ == "__main__":
    root, out = map(Path, sys.argv[1:3])
    for i in read("paired").hill:
        one(root / "experiment", i)
    compile_results(root, out)
