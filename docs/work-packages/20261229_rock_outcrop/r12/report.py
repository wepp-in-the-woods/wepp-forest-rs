"""Generate a self-contained Cedar comparison from the checked public tables."""

import json
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent


def table(name):
    return pd.read_csv(here / "results" / name)


def build():
    daily = table("outlet.csv.gz").set_index("date")
    events = table("events.csv")
    days = {}
    for row in events[events.model == "C"].itertuples():
        w = daily.loc[row.first : row.last]
        assert len(w) == 7
        days[row.date] = w.reset_index().round(7).to_dict("records")
    scores = table("scores.csv")
    metrics = {
        key: frame.set_index("model").to_dict("index")
        for key, frame in scores.groupby("group")
    }
    annual = table("annual.csv").groupby("model").mean(numeric_only=True)
    flow = table("flow.csv").query("sample=='all'").set_index("model")
    sediment = table("sediment.csv").set_index("model")
    budget = (
        annual.drop(columns=["year", "capacity"])
        .join(flow)
        .join(sediment)
        .to_dict("index")
    )
    hills = table("hills.csv.gz")
    h = {}
    for (i, a), r in hills.groupby(["hill", "model"]):
        assert len(r) == 1
        h.setdefault(int(i), {})[a] = [
            round(r[k].iloc[0], 5)
            for k in ["surface_m3", "lateral_m3", "bottom_drainage_m3", "sediment_kg"]
        ]
    soils = {}
    fields = [
        "ofe",
        "chosen",
        "mukey",
        "mineral_cokey",
        "use",
        "D0",
        "C",
        "old_ksat_mm_h",
        "new_ksat_mm_h",
        "old_bottom_k",
        "new_bottom_k",
        "old_critical_shear_pa",
        "new_critical_shear_pa",
    ]
    for row in table("profiles.csv").itertuples():
        soils.setdefault(row.hill, []).append([getattr(row, k) for k in fields])
    data = json.dumps(
        {"weeks": days, "metrics": metrics, "budget": budget, "toe": h, "soil": soils},
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    theme = (here.parents[3] / "tools/pages/theme.css").read_text()
    doc = (
        (here / "viewer.html")
        .read_text()
        .replace("@@THEME@@", theme)
        .replace("@@DATA@@", data)
    )
    (here / "cedar-replay.html").write_text(doc)


if __name__ == "__main__":
    build()
