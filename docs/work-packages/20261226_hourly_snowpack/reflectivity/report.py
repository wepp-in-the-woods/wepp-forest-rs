"""Render the two distinct experiments in one offline report."""

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def frame(path):
    return pd.read_csv(path).to_json(orient="records", double_precision=6)


def traces(folder):
    x = pd.read_parquet(folder / "CDParchive.parquet")
    assert x.manual.dropna().index.hour.to_numpy().tolist() == [12] * 297
    noon = x.loc[x.index.hour == 12, ["season", "manual"]].copy()
    noon.index = noon.index.normalize()
    for field in ["scalar", "empirical", "measured_daily"]:
        y = pd.read_parquet(folder / (field + ".parquet"))
        noon[field] = y.swe[y.index.hour == 12].to_numpy()
    lit = x[x.depth.gt(0) & x.sw.gt(20) & x.albedo.notna()]
    for field in ["albedo", "age"]:
        noon[field] = (lit[field] * lit.sw).groupby(
            lit.index.normalize()
        ).sum() / lit.sw.groupby(lit.index.normalize()).sum()
    noon["snow"] = x.snow.groupby(x.index.normalize()).sum()
    noon["date"] = noon.index.strftime("%Y-%m-%d")
    return json.dumps(
        {
            int(k): json.loads(
                g.drop(columns="season").to_json(
                    orient="records", date_format="iso", double_precision=4
                )
            )
            for k, g in noon.groupby("season")
        },
        separators=(",", ":"),
    )


def main(folder):
    html = (HERE / "viewer.html").read_text()
    html = html.replace(
        "@@THEME@@", (HERE.parents[3] / "tools/pages/theme.css").read_text()
    )
    html = html.replace("@@DAYS@@", traces(folder))
    for key in ["comparison", "age", "radiation"]:
        html = html.replace("@@" + key + "@@", frame(folder / (key + ".csv")))
    assert "@@" not in html
    (folder / "radiation.html").write_text(html)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
