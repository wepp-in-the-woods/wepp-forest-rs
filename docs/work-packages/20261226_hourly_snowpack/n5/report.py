"""Build the offline N5 comparison from checked aggregate histories and N4 station files."""

import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd
from stage import HERE

N4 = HERE.parent / "n4"
UPDATED = HERE.parent / "frost/updated"
FIELDS = [
    "q",
    "swe",
    "depth",
    "precip",
    "snow",
    "liquid",
    "soil",
    "ice",
    "base",
    "surface",
    "lateral",
]


def records(df):
    return json.loads(df.to_json(orient="records", double_precision=8))


def encode(v):
    return base64.b64encode(
        gzip.compress(
            json.dumps(v, separators=(",", ":"), allow_nan=False).encode(),
            compresslevel=5,
            mtime=0,
        )
    ).decode()


def values(df, fields):
    return {
        f: json.loads(
            df[f].to_json(orient="values", date_format="iso", double_precision=5)
        )
        for f in fields
    }


def build(root, stations):
    data = {
        k: records(pd.read_csv(HERE / (k + ".csv")))
        for k in [
            "skill",
            "paired",
            "season",
            "timing",
            "floods",
            "storms",
            "account",
            "retention",
            "seasonal_water",
            "grids",
        ]
    }
    data["grids"] = [r for r in data["grids"] if r["group"] == "all"]
    data["blocks"] = {}
    for basin in ["blackwood", "cedar"]:
        q = pd.read_csv(HERE / f"{basin}.csv", parse_dates=["date"], index_col="date")
        histories = list((root / basin).glob("*/all.parquet"))
        assert len(histories) == 8
        for case in sorted(histories):
            y = pd.read_parquet(case)
            key = basin + "/" + case.parent.name
            y["depth"] /= 1000  # land depths in mm, display m like the survey product
            data["blocks"][key] = encode(values(y, FIELDS))
        z = q.reindex(y.index)
        fields = ["obs", "estimated"]
        if basin == "blackwood":
            fields += ["F", "F_flag"]
        data["blocks"][basin] = encode(values(z, fields))
    data["stations"] = []
    scores = pd.read_csv(UPDATED / "sites.csv")
    runs = pd.read_csv(N4 / "runs.csv").query("weather=='daily'")
    data["sites"] = records(scores.query("weather=='daily'"))
    for i, g in runs.groupby("id"):
        folder = stations / str(i)
        r = g.iloc[0]
        data["stations"].append(
            {
                "id": int(i),
                "name": r["name"],
                "start": r["from"],
                "end": r.to,
                "group": r.group,
            }
        )
        y = pd.read_parquet(folder / "daily.parquet").loc[r["from"] : r.to]
        v = {"obs": values(y, ["swe", "depth"])}
        for row in g.itertuples():
            x = pd.read_parquet(folder / (row.key + ".parquet")).loc[y.index]
            v[row.mode + "-" + row.case] = values(x, ["swe", "depth"])
        data["blocks"][str(i)] = encode(v)
    html = (
        (HERE / "viewer.html")
        .read_text()
        .replace("@@THEME@@", (HERE.parents[3] / "tools/pages/theme.css").read_text())
    )
    html = html.replace(
        '<script src="viewer.js"></script>',
        "<script>" + (HERE / "viewer.js").read_text() + "</script>",
    )
    (HERE / "transfer.html").write_text(
        html.replace(
            "@@DATA@@", json.dumps(data, allow_nan=False, separators=(",", ":"))
        )
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
