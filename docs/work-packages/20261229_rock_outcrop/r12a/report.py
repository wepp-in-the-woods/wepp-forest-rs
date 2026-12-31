"""Build one standalone Cedar report from the archived CSVs."""

import json
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
root = here.parents[3]


def table(name):
    return pd.read_csv(here / "results" / name)


def generate():
    daily = table("daily.csv.gz").set_index("date")
    windows = table("windows.csv")
    loads = table("loads.csv").set_index("model")
    flow = table("discharge.csv").query("sample=='all'").set_index("model")
    years = table("annual.csv")
    low = table("low.csv").groupby("model").sim.mean()
    floods = {}
    for row in table("floods.csv").query("model=='H'").itertuples():
        week = daily.loc[
            row.first : row.last,
            ["obs", "estimated", "wepp_260430", "D0", "C", "H", "F_t", "E_t", "C_t"],
        ]
        assert len(week) == 7
        floods[row.date] = week.reset_index().round(7).to_dict("records")
    sediment = table("sediment.csv.gz")
    events = table("episodes.csv")
    study = {}
    for a in ("C", "E", "F"):
        f = sediment[sediment.model == a].set_index("date")
        ep = events[events.model == a].sort_values("rank")
        assert len(ep) == loads.at[a, "episodes"]
        total = f.sum(numeric_only=True)
        study[a] = {
            "events": ep.round(9).to_dict("records"),
            "annual": f.groupby(f.index.str[:4])
            .sum(numeric_only=True)
            .round(8)
            .to_dict("index"),
            "all": total.to_dict(),
        }
    flags = sediment.pivot(index="date", columns="model", values="event")
    union = flags.C | flags.E
    groups = flags[union].groupby((union != union.shift()).cumsum()[union]).any()
    exact = events[events.model == "C"].merge(
        events[events.model == "E"], on=["first", "last"], suffixes=("_C", "_E")
    )
    matched = {
        "common": int((flags.C & flags.E).sum()),
        "extra": int((flags.C & ~flags.E).sum()),
        "lost": int((flags.E & ~flags.C).sum()),
        "both": int((groups.C & groups.E).sum()),
        "nNew": int((groups.C & ~groups.E).sum()),
        "nLost": int((~groups.C & groups.E).sum()),
        "exact": len(exact),
        "more": int((exact.before_t_C > exact.before_t_E).sum()),
        "less": int((exact.before_t_C < exact.before_t_E).sum()),
    }
    result = {}
    for a in ["A", "D0", "F", "E", "C", "H"]:
        mean = (
            years[years.model == a].drop(columns=["capacity"]).mean(numeric_only=True)
        )
        data = windows[windows.model == a].set_index("group").to_dict("index")
        result[a] = {
            "annual": mean.dropna().to_dict(),
            "flow": flow.loc[a].to_dict(),
            "windows": data,
            "mass": loads.loc[a].to_dict() if a != "H" else None,
            "low": float(low[a]),
        }
    obj = {
        "models": result,
        "season": table("season.csv").round(7).to_dict("records"),
        "groups": table("groups.csv").round(5).to_dict("records"),
        "paired": matched,
        "floods": floods,
        "tracers": study,
        "lowObs": float(table("low.csv").obs.mean()),
    }
    assert len(floods) == 100
    payload = json.dumps(obj, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    doc = (
        (here / "viewer.html")
        .read_text()
        .replace("@@THEME@@", (root / "tools/pages/theme.css").read_text())
        .replace("@@DATA@@", payload)
    )
    (here / "cedar-hydraulics.html").write_text(doc)


if __name__ == "__main__":
    generate()
