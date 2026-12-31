"""Build the Cedar hydraulic comparison without model execution or network access."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent


def table(name):
    return pd.read_csv(here / "results" / name)


def records(frame):
    return frame.round(7).to_dict("records")


def mask(hills):
    r0 = here.parent / "r0/results"
    p = pd.read_csv(r0 / "pixels.csv.gz")
    ids = pd.read_csv(r0 / "hill_areas.csv")
    assert len(p) == 192583 and len(ids) == 864
    np.testing.assert_array_equal(hills.hill, ids.hill)
    np.testing.assert_array_equal(p.groupby("hill").size() * 100, ids.mapped_m2)
    y = p.row - p.row.min()
    x = p.col - p.col.min()
    grid = np.zeros((y.max() + 1, x.max() + 1), dtype=int)
    grid[y, x] = p.hill
    f = grid.ravel()
    changes = np.r_[0, np.flatnonzero(np.diff(f)) + 1, len(f)]
    series = np.column_stack((f[changes[:-1]], np.diff(changes)))
    np.testing.assert_array_equal(np.repeat(series[:, 0], series[:, 1]), f)
    hills["topaz"] = ids.topaz
    return {
        "width": grid.shape[1],
        "height": grid.shape[0],
        "runs": series.ravel().tolist(),
    }


def build():
    hills = table("hills.csv")
    d = table("daily.csv.gz").set_index("date")
    events = table("events.csv")
    floods = []
    for date, g in events.groupby("date"):
        r = g.iloc[0]
        w = d.loc[
            r["first"] : r["last"],
            ["obs", "estimated", "wepp_260430", "C_q", "U_q", "H_q"],
        ]
        assert len(w) == 7 and w.index[3] == date and len(g) == 3
        fields = [
            "model",
            "sim7_mm",
            "obs7_mm",
            "sim3_mm",
            "surface",
            "lateral",
            "springs",
            "opening",
            "recharge",
            "lag",
            "miss",
            "mae",
        ]
        floods.append(
            {
                "date": date,
                "week": records(w.reset_index()),
                "metrics": g[fields].round(6).set_index("model").to_dict("index"),
            }
        )
    assert len(floods) == 100
    data = {"mask": mask(hills), "hills": records(hills), "floods": floods}
    for name in (
        "monthly",
        "annual",
        "low",
        "discharge",
        "windows",
        "contrasts",
        "contributors",
        "sensitivity",
        "groups",
        "weights",
    ):
        data[name] = records(table(name + ".csv"))
    payload = json.dumps(data, allow_nan=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    theme = (here.parents[3] / "tools/pages/theme.css").read_text()
    doc = (
        (here / "viewer.html")
        .read_text()
        .replace("@@THEME@@", theme)
        .replace("@@DATA@@", payload)
    )
    (here / "cedar-boundary.html").write_text(doc)


if __name__ == "__main__":
    build()
