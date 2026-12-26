"""Render portable, rounded dry-spell trajectories and full-record means."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import HERE, SITES


def series(work):
    z = pd.read_parquet(work / "series.parquet")
    # RST and HP have identical phase-free trajectories for the last two
    # controls. Store a single copy per temperature source.
    sites = {}
    for station, subset in z.groupby("site"):
        names = {}
        for (case, trial), x in subset.groupby(["case", "trial"]):
            if case.startswith("hp") and trial in ("density", "limit"):
                continue
            key = case + "-" + trial
            names[key] = x.reset_index(drop=True)
        ref = names["rst-daily-continuous"]
        assert all(t.day.equals(ref.day) for t in names.values())
        pieces = {}
        for start, x in ref.groupby("spell"):
            i, j = x.index[0], x.index[-1] + 1

            def close(t, left, right, unit, i=i, j=j):
                a = np.r_[t[left].iat[i], t[right].to_numpy()[i:j]]
                return [round(v * unit) if np.isfinite(v) else None for v in a]

            rec = {
                "obs": [
                    close(ref, "obs0", "obs", 10000),
                    close(ref, "obs_d0", "obs_depth", 10000),
                ]
            }
            for key, t in names.items():
                rec[key] = [
                    close(t, "s0", "s", 10000),
                    close(t, "d0", "depth", 10000),
                    close(t, "rho0", "rho", 10),
                    np.rint(t["melt"].to_numpy()[i:j] * 10000).astype(int).tolist(),
                ]
            pieces[str(start.date())] = rec
        sites[int(station)] = {"name": SITES.loc[station, "name"], "spells": pieces}
    return sites


def render(work):
    data = {"sites": series(work)}
    for name in ["dry", "months", "wet", "intervals"]:
        t = pd.read_csv(HERE / (name + ".csv"))
        if "mode" in t:
            t = t[t["mode"] == "D"]
        data[name] = t.to_dict("records")
    html = (HERE / "viewer.html").read_text()
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    for name, value in {
        "THEME": theme,
        "STYLE": (HERE / "retention.css").read_text(),
        "DATA": json.dumps(data, separators=(",", ":"), allow_nan=False),
        "SCRIPT": (HERE / "retention.js").read_text(),
    }.items():
        assert html.count("@@" + name + "@@") == 1
        html = html.replace("@@" + name + "@@", value)
    (HERE / "retention.html").write_text(html)


if __name__ == "__main__":
    render(Path(sys.argv[1]))
