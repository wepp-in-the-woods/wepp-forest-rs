"""Render the standalone Cedar hillslope atlas from the R0 and R1 reductions."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import HERE, R0, load


def rows(d):
    return json.loads(d.to_json(orient="records", double_precision=7))


def build(root, destination):
    def read(name):
        return pd.read_csv(root / (name + ".csv"))

    o = read("ofes")
    idx = pd.MultiIndex.from_frame(o[["hill", "ofe"]])
    p = pd.read_csv(R0 / "pixels.csv.gz")
    # One grid. Retain both inactive catchment pixels and original survey membership.
    y = p.row.to_numpy() - p.row.min()
    x = p.col.to_numpy() - p.col.min()
    key = idx.get_indexer(pd.MultiIndex.from_frame(p[["hill", "ofe"]]))
    mu = load("units")
    raw = pd.Index(mu.mukey).get_indexer(p.mukey)
    grid = np.zeros((y.max() + 1, x.max() + 1), int)
    grid[y, x] = 1 + raw + len(mu) * (key + 1)
    z = grid.ravel()
    edges = np.r_[0, np.flatnonzero(np.diff(z)) + 1, len(z)]
    data = {
        "grid": [
            *grid.shape,
            np.column_stack([z[edges[:-1]], np.diff(edges)]).ravel().tolist(),
        ],
        "units": rows(mu),
    }
    data["terrain"] = rows(o)
    data["knots"] = {
        int(i): g[["ofe", "x_m", "gradient_pct", "elevation_m"]]
        .round(5)
        .values.tolist()
        for i, g in read("knots").groupby("hill")
    }
    data["A"] = rows(
        load("layers")
        .query("hill in @o.hill")
        .rename(columns={"bottom_mm": "depth_mm", "rock_pct": "fragments_pct"})
    )
    data["B"] = rows(read("layers"))
    data["contacts"] = rows(read("contacts"))
    data["foot"] = rows(load("footprints").query("hill in @o.hill"))
    data["events"] = rows(load("events").query("autumn"))
    data["nlcd"] = rows(
        pd.concat([read(n + "_nlcd") for n in ["cedar", "blackwood"]]).query(
            "group=='dominant'"
        )
    )
    for name in [
        "windows",
        "responses",
        "matches",
        "cover_summary",
        "paired",
        "groups",
        "impact",
        "relations",
        "paired_controls",
    ]:
        data[name] = rows(read(name))
    for arm in ["A", "B"]:
        for key, cols in [
            (
                "local",
                [
                    "opening",
                    "arrival",
                    "departure",
                    "liquid",
                    "basal",
                    "closing",
                    "capacity",
                ],
            ),
            ("days", ["surface", "lateral", "recharge", "soil"]),
        ]:
            a = read(key + "_" + arm)
            data[key + arm] = {
                int(i): g[cols].round(5).values.tolist() for i, g in a.groupby("hill")
            }
            for i, g in a.groupby("hill"):
                count = len(o[o.hill == i]) if key == "local" else 1
                assert list(g.event) == [
                    e["date"]
                    for _ in range(count)
                    for e in data["events"]
                    for _ in range(7 if key == "days" else 1)
                ]
    html = (
        (HERE / "viewer.html")
        .read_text()
        .replace("@@STYLE@@", (HERE.parents[3] / "tools/pages/theme.css").read_text())
    )
    destination.write_text(
        html.replace(
            "@@DATA@@",
            json.dumps(data, allow_nan=False, separators=(",", ":")).replace(
                "</", "<\\/"
            ),
        )
    )


if __name__ == "__main__":
    build(
        Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "results",
        Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "hillslopes.html",
    )
