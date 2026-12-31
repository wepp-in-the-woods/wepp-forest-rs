"""Build the standalone Blackwood assessment from the published evidence only."""

import json
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
tables = here / "assessment"


def read(name):
    return pd.read_csv(tables / f"{name}.csv")


def build():
    data = {}
    for name in (
        "fit",
        "annual",
        "season",
        "budget",
        "pools",
        "storms",
        "windows",
        "stations",
        "frequency",
        "sources",
        "closure",
        "routes",
        "screens",
    ):
        data[name] = read(name)
    assert len(data["screens"]) == 684
    assert len(data["stations"]) == 14
    data["screens"]["target"] = data["screens"].target.astype(str)
    data["grids"] = read("grids").query("source=='ASO' and group=='all' and close==end")
    assert len(data["grids"]) == 3
    data["sites"] = read("station_years")[
        ["site", "hill", "year", "model", "peak", "observed", "lag"]
    ]
    data["weather"] = read("weather_effects").query("period in ['common','1997-01-01']")
    assert len(data["weather"]) == 112
    events = read("events").query("pool=='all' and model!='F'").sort_values("rank")
    q = read("outlet").set_index("date")
    week = []
    for t in events.date.unique():
        idx = q.index.get_loc(t)
        week.append(
            q.iloc[idx - 3 : idx + 4][["obs", "native", "A", "C", "estimated"]]
            .reset_index()
            .assign(event=t)
        )
    data["week"] = pd.concat(week)
    assert len(data["week"]) == 350
    data["peaks"] = events
    data["blocks"] = (
        read("blocks")
        .query("model!='F'")
        .pivot(index=["event", "start", "observed"], columns="model", values="sim")
        .reset_index()
    )
    assert len(data["blocks"]) == 480
    loads = read("loads")
    data["rank"] = pd.DataFrame(
        {
            k: loads[k].nlargest(100).to_numpy() / 1000
            for k in ["observed", "native", "A", "F", "C"]
        }
    )
    screens = data["screens"]
    assert screens.case.value_counts().to_dict() == {"F": 342, "C": 342}
    payload = {
        k: json.loads(df.to_json(orient="records", double_precision=12))
        for k, df in data.items()
    }
    html = (
        (here / "viewer.html")
        .read_text()
        .replace("@@THEME@@", (here.parents[3] / "tools/pages/theme.css").read_text())
    )
    encoded = json.dumps(
        payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).replace("<", r"\u003c")
    (here / "blackwood.html").write_text(html.replace("@@DATA@@", encoded))


if __name__ == "__main__":
    build()
