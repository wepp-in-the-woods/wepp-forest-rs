"""Build an offline viewer. Compress each station and forcing independently."""

import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd
from collect import HERE, RUNS

work = Path(sys.argv[1])


def records(name):
    return json.loads(
        pd.read_csv(HERE / (name + ".csv")).to_json(
            orient="records", double_precision=6
        )
    )


def block(group):
    r = group.iloc[0]
    folder = work / str(r.id)
    x = pd.read_parquet(folder / (r.weather + ".parquet")).loc[r["from"] : r.to]
    data = {
        "obs": x[["swe", "depth"]].to_json(
            orient="values", date_format="iso", double_precision=4
        )
    }
    for j in group.itertuples():
        path = folder / (j.key + ".parquet")
        if (folder / j.key / "interchange/H.wat.parquet").exists():
            z = pd.read_parquet(path).loc[x.index]
            data[j.mode + j.case] = z[
                ["swe", "depth", "snow", "rain", "release"]
            ].to_json(orient="values", date_format="iso", double_precision=4)
    body = "{" + ",".join(json.dumps(k) + ":" + v for k, v in data.items()) + "}"
    return base64.b64encode(
        gzip.compress(body.encode(), compresslevel=5, mtime=0)
    ).decode()


info = {name: records(name) for name in ["sites", "summary", "failures", "intervals"]}
info["stations"] = json.loads(
    RUNS.drop_duplicates(["id", "weather"])[
        ["id", "weather", "group", "name", "start", "end"]
    ].to_json(orient="records")
)
info["blocks"] = {
    str(site) + weather: block(g)
    for (site, weather), g in RUNS.groupby(["id", "weather"])
}
html = (
    (HERE / "viewer.html")
    .read_text()
    .replace("@@THEME@@", (HERE.parents[3] / "tools/pages/theme.css").read_text())
)
(HERE / "stations.html").write_text(
    html.replace(
        '<script src="viewer.js"></script>',
        "<script>" + (HERE / "viewer.js").read_text() + "</script>",
    ).replace("@@DATA@@", json.dumps(info, separators=(",", ":")))
)
