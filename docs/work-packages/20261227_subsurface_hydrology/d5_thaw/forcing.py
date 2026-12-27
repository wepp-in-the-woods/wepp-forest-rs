"""Check the observed runs against originals and join supplied hourly water to HBP."""

import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from evaluate import BINARY, CASES, DAYS, MANIFEST, hashes, ledgers, path, sha, trace

HOURS = list(range(1, 25))


def supply(root):
    rows = []
    with (root / "1.log").open() as stream:
        for line in stream:
            if line.startswith("RAIN,"):
                _, year, day, col, melt, liquid, net, series = line.split(",", 7)
                bins = json.loads(series)
                assert len(bins) == 24 and min(bins) >= 0
                rows.append(
                    [
                        int(year),
                        int(day),
                        int(col),
                        melt == "true",
                        float(liquid),
                        float(net),
                        *bins,
                    ]
                )
    rain = pd.DataFrame(
        rows, columns=["year", "day", "col", "melt", "release", "net", *HOURS]
    )
    gate, _, _ = trace(root)
    assert len(gate) == len(rain)
    # Selected Julian days are disjoint between 1997 and 1999.
    joined = rain.merge(gate, on=["day", "col"], validate="one_to_one")
    assert len(joined) == len(gate) and (joined.used == joined.natural).all()
    assert (joined["melt"] == joined.hourly).all()
    np.testing.assert_allclose(
        joined[HOURS].sum(axis=1), joined.net.clip(lower=0), rtol=2e-7, atol=1e-11
    )
    np.testing.assert_allclose(
        joined.release, joined.liquid_m, rtol=0, atol=np.finfo(float).eps
    )
    return joined


def observe(work, archive, case, arm, tables):
    base = work / "watch" / arm
    key = path(case)
    n = case[2]
    root = base / key
    record = hashes(root)
    match = hashes((archive if arm == "parent" else work) / key)
    assert match == record
    if arm == "parent":
        assert record == MANIFEST.loc[key, list(record)].to_dict()
    tables["watch_manifest"].append(
        dict(
            path=key,
            arm=arm,
            **record,
            binary=sha(base / BINARY),
            **ledgers(root, DAYS, 8),
        )
    )
    water = pd.read_csv(
        io.BytesIO(subprocess.check_output([work / "hours", root / "hills/1/H1.hbp"]))
    ).pivot(index=["year", "julian"], columns="hour", values="surface_m3")
    assert water.columns.tolist() == HOURS
    water = (
        water.reindex(
            pd.MultiIndex.from_arrays([DAYS.year, DAYS.day_of_year]), fill_value=0
        )
        / 12.8
    )
    days = supply(root)
    assert len(days) == 9 * n
    for (year, day), g in days.groupby(["year", "day"]):
        assert sorted(g.col) == list(range(1, n + 1))
        date = pd.Timestamp(int(year), 1, 1) + pd.Timedelta(days=int(day) - 1)
        label = {"path": key, "arm": arm, "date": date}
        received = g[HOURS].mean(axis=0) * 1000
        q = water.loc[year, day]
        only = (
            (g.surface_ice_m >= 1e-5)
            & (g.front_m == 0)
            & (g.min_c > 0)
            & (g.swe_m == 0)
            & (g.tail_m == 0)
            & ~g.timed
        )
        if (year, day) == (1999, 55):
            for condition, group in g.groupby(only):
                tables["february24"].append(
                    dict(
                        **label,
                        ice_only=condition,
                        columns=len(group),
                        active_columns=" ".join(map(str, sorted(group.col)))
                        if condition
                        else "",
                        winter=group.used.sum(),
                        hourly_release=group["melt"].sum(),
                        snowfall_mm=group.snowfall_m.mean() * 1000,
                        closing_swe_mm=group.close_swe_m.mean() * 1000,
                        liquid_mm=group.liquid_m.mean() * 1000,
                        net_mm=group[HOURS].sum(axis=1).mean() * 1000,
                        first_two_mm=group[[1, 2]].sum(axis=1).mean() * 1000,
                    )
                )
        tables["forcing"].append(
            dict(
                **label,
                tmin=g.min_c.iloc[0],
                winter=g.used.sum(),
                ice_only=only.sum(),
                hourly_release=g["melt"].sum(),
                opening_ice_mm=g.surface_ice_m.mean() * 1000,
                opening_swe_mm=g.swe_m.mean() * 1000,
                precip_mm=g.precip_m.mean() * 1000,
                liquid_mm=g.liquid_m.mean() * 1000,
                net_mm=received.sum(),
                first_two_mm=received.iloc[:2].sum(),
                surface_mm=q.sum(),
                peak_mm_h=q.max(),
                peak_hour=q.idxmax() if q.sum() > 0 else None,
                centroid_h=q @ (np.arange(24) + 0.5) / q.sum() if q.sum() > 0 else None,
            )
        )
        for hour in HOURS:
            tables["supply"].append(
                dict(**label, hour=hour, net_mm=received[hour], surface_mm=q[hour])
            )


def main(work, archive):
    tables = {k: [] for k in ["watch_manifest", "forcing", "supply", "february24"]}
    for case in (CASES[0], CASES[2]):
        for arm in ("parent", "trial"):
            observe(work, archive, case, arm, tables)
    for name, rows in tables.items():
        pd.DataFrame(rows).to_csv(
            work / f"{name}.csv", index=False, float_format="%.12g"
        )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
