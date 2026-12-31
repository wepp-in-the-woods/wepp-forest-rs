"""Embed the frozen R0 tables and cropped pixel grid into the standalone study."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
DATA = BASE / "results"


def read(name):
    return pd.read_csv(DATA / (name + ".csv"))


def rows(df):
    return json.loads(df.to_json(orient="records", double_precision=9))


def build():
    p = read("ofes")
    g = pd.read_csv(DATA / "pixels.csv.gz")
    units = read("units")
    # Encode OFE row and local map-unit index together. Zero is outside the hill mask.
    lookup = pd.MultiIndex.from_frame(p[["hill", "ofe"]])
    ix = lookup.get_indexer(pd.MultiIndex.from_frame(g[["hill", "ofe"]]))
    mu = pd.Index(units.mukey).get_indexer(g.mukey)
    assert ix.min() == mu.min() == 0
    y = g.row.values - g.row.min()
    x = g.col.values - g.col.min()
    grid = np.zeros((y.max() + 1, x.max() + 1), dtype=int)
    grid[y, x] = 1 + ix * len(units) + mu
    flat = grid.ravel()
    edges = np.r_[0, np.flatnonzero(np.diff(flat)) + 1, len(flat)]
    rle = np.column_stack([flat[edges[:-1]], np.diff(edges)]).ravel()
    data = {
        n: rows(read(n))
        for n in [
            "units",
            "components",
            "horizons",
            "restrictions",
            "storage",
            "events",
            "scores",
            "transitions",
        ]
    }
    data["ofes"] = rows(
        p[
            [
                "hill",
                "ofe",
                "topaz",
                "mapped_rock",
                "assigned_rock",
                "mapped_m2",
                "area_m2",
                "assigned",
                "pixels",
                "leading_keys",
                "share",
                "mean_d8_m",
                "specialization",
                "sat_mm",
                "forest_pixels_fraction",
            ]
        ]
    )
    daily = read("daily")
    days = set()
    for start in read("events").first_index:
        days.update(range(start - 1, start + 6))
    data["daily"] = rows(daily.iloc[sorted(days)])
    data["grid"] = [*grid.shape, rle.tolist()]
    style = (BASE.parents[3] / "tools/pages/theme.css").read_text()
    page = (
        (BASE / "viewer.html")
        .read_text()
        .replace("@@STYLE@@", style)
        .replace(
            "@@DATA@@",
            json.dumps(data, separators=(",", ":"), allow_nan=False).replace(
                "</", "<\\/"
            ),
        )
    )
    (BASE / "inventory.html").write_text(page)


if __name__ == "__main__":
    build()
