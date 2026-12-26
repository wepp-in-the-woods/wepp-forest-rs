"""Bundle the matched observations for every cold outflow run and two contrasts."""

import json
import sys
from pathlib import Path

import pandas as pd
from sources import HERE


def render(root):
    windows = []
    runs = pd.read_csv(HERE / "runs.csv", parse_dates=["start", "end"])
    controls = pd.DataFrame(
        [
            {"site": "CDP", "start": pd.Timestamp(t), "end": pd.Timestamp(t)}
            for t in ("2002-03-26 11:00", "2000-04-22 14:00")
        ]
    )
    records = pd.concat([runs, controls]).sort_values(["site", "start"])
    for site, events in records.groupby("site"):
        df = pd.read_parquet(root / (site + ".parquet"))
        for row in events.itertuples():
            margin = pd.Timedelta(hours=24)
            y = df.loc[row.start - margin : row.end + margin]
            v = y.reindex(
                columns=[
                    "p",
                    "rain",
                    "snow",
                    "q5",
                    "q1",
                    "air",
                    "skin",
                    "low",
                    "high",
                    "depth",
                    "n",
                    "bottom",
                    "top",
                    "sw",
                    "state",
                    "weather",
                    "prior24",
                    "strict",
                ]
            ).copy()
            v.insert(0, "time", v.index.strftime("%Y-%m-%d %H:%M"))
            windows.append(
                {
                    "site": site,
                    "start": row.start.strftime("%Y-%m-%d %H:%M"),
                    "length": int(row.hours) if pd.notna(row.hours) else 0,
                    "rows": json.loads(
                        v.to_json(
                            orient="records", date_format="iso", double_precision=6
                        )
                    ),
                }
            )
    page = (HERE / "viewer.html").read_text()
    for k, v in {
        "THEME": (HERE.parents[3] / "tools/pages/theme.css").read_text(),
        "CSS": (HERE.parent / "air/air.css").read_text(),
        "WINDOWS": json.dumps(windows, separators=(",", ":"), allow_nan=False),
        "PROFILES": pd.read_csv(HERE / "profiles.csv").to_json(orient="records"),
        "BALANCES": pd.read_csv(HERE / "balances.csv").to_json(orient="records"),
    }.items():
        page = page.replace("@@" + k + "@@", v)
    assert "@@" not in page
    (HERE / "outflow.html").write_text(page)


if __name__ == "__main__":
    render(Path(sys.argv[1]))
