"""One-factor contrasts and crossed-profile attributions on the registered windows."""

import sys
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from sync_histories import ARCHIVE, controls, home
from sync_reduce import collect, write


def contrasts(b):
    def key(t, k, n):
        return f"{t}-{k}/{b}/D-room-{n}"

    if b == "blackwood":
        for n, m in pairwise([80, 160, 320]):
            yield "soil", key(0.25, 8, n), key(0.25, 8, m)
        for n in [80, 160]:
            yield "surface", key(0.5, 8, n), key(0.25, 8, n)
    for t, steps, counts in [
        (1, 8, [20, 40, 80]),
        *((0.5, k, [40, 80, 160]) for k in [8, 16, 32]),
    ]:
        for n, m in pairwise(counts):
            yield "soil", key(t, steps, n), key(t, steps, m)
    for n, targets in [(20, [2, 1]), (40, [2, 1, 0.5]), (80, [1, 0.5])]:
        for old, new in pairwise(targets):
            yield "surface", key(old, 8, n), key(new, 8, n)
    for t, n, clocks in [
        (1, 40, [4, 8, 16, 32, 60, 120]),
        (0.5, 40, [8, 16, 32]),
        (0.5, 80, [8, 16, 32]),
        (0.5, 160, [8, 16, 32, 60]),
    ]:
        for old, new in pairwise(clocks):
            yield "time", key(t, old, n), key(t, new, n)
        if len(clocks) > 3:
            for k in [8, 16, 32]:
                yield "reference", key(t, k, n), key(t, clocks[-1], n)


def compare(root):
    data = pd.read_csv(root / "planes.csv").query("arm=='integrated'").set_index("run")
    events = (
        pd.read_csv(root / "storms.csv")
        .query("arm=='integrated'")
        .drop(columns="arm")
        .set_index(["run", "date"])
    )
    annual = []
    storms = []
    daily = []
    fields = [
        "surface",
        "lateral",
        "base",
        "delivery",
        "et",
        "basal",
        "uptake",
        "jas_et",
        *[f"stock_{i}" for i in range(0, 80, 20)],
    ]
    for basin in ["blackwood", "cedar"]:
        for axis, a, b in contrasts(basin):
            info = {"basin": basin, "factor": axis, "old": a, "new": b}
            if axis != "soil":
                assert data.at[a, "deck"] == data.at[b, "deck"]
            row = (data.loc[b, fields] - data.loc[a, fields]).to_dict()
            annual.append(
                {**info, **row, "max_band_mm": max(abs(row[k]) for k in fields[-4:])}
            )
            for day, prev in events.loc[a].iterrows():
                storms.append(
                    {**info, "date": day, **(events.loc[(b, day)] - prev).to_dict()}
                )
            first, last = [
                pd.read_parquet(root / "integrated" / key / "summary.parquet")
                for key in (a, b)
            ]
            assert first.index.equals(last.index)
            for field in ["surface", "lateral", "base", "et", "soil"]:
                diff = last[field] - first[field]
                date = diff.abs().idxmax()
                daily.append(
                    {
                        **info,
                        "quantity": field,
                        "date": str(date.date()),
                        "prior": first.at[date, field],
                        "value": last.at[date, field],
                        "max_abs": abs(diff[date]),
                        "full_delta": diff.iloc[-1] if field == "soil" else diff.sum(),
                    }
                )
    write(annual, "increments", root)
    write(storms, "event_steps", root)
    write(daily, "daily", root)


def origins(root):
    def trace(name):
        with name.open("rb") as f:
            for x in f:
                if x.startswith(b"ROOT,"):
                    yield x

    rows = []
    for j in controls():
        old = home(ARCHIVE, j)
        new = home(root / "cascade", j)
        for a, b in zip(trace(old / "1.err"), trace(new / "1.err"), strict=True):
            if a == b:
                continue
            before, after = [np.fromstring(x[5:], sep=",") for x in [a, b]]
            field = np.flatnonzero(before != after)[0]
            assert field >= 12
            layer, slot = divmod(int(field) - 12, 7)
            name = [
                "thickness",
                "before_uptake",
                "after_uptake",
                "ice",
                "fc",
                "threshold",
                "ul",
            ][slot]
            rows.append(
                {
                    "run": str(new.relative_to(root / "cascade")),
                    "year": int(before[0]),
                    "julian": int(before[1]),
                    "column": int(before[2]),
                    "layer": layer + 1,
                    "field": name,
                    "prior_m": before[field],
                    "value_m": after[field],
                    "change_m": after[field] - before[field],
                }
            )
            break
    pd.DataFrame(rows).to_csv(root / "first.csv", index=False, float_format="%.17g")


def crossed(root):
    x = pd.read_csv(root / "integrated/swap.csv").set_index(["grid_m", "prior_grid_m"])
    rows = []
    for a, b in pairwise([2, 1, 0.5]):
        for order in ["grid_first", "profile_first"]:
            for field in ["surface_mm", "side_mm", "peak_mm_h"]:
                y = x[field]
                cross = y[b, a] if order == "grid_first" else y[a, b]
                first = cross - y[a, a]
                second = y[b, b] - cross
                grid, profile = (
                    (first, second) if order == "grid_first" else (second, first)
                )
                rows.append(
                    {
                        "coarse": a,
                        "fine": b,
                        "order": order,
                        "field": field,
                        "grid": grid,
                        "profile": profile,
                        "net": y[b, b] - y[a, a],
                    }
                )
    write(rows, "attribution", root)


if __name__ == "__main__":
    work = Path(sys.argv[1])
    from fine import jobs as refined

    collect(work, [("integrated", j) for j in refined()])
    origins(work)
    compare(work)
    crossed(work)
