"""Embed the linked event histories and all daily summaries in a single offline file."""

import json
import sys
from pathlib import Path

import pandas as pd
from mixing import HERE, MAIN, SITES


def histories(work):
    src = pd.read_parquet(work / "pairs.parquet")
    z = src[(src["mode"] == "D") & (src.case == MAIN) & src.event.notna()]
    items = []
    for (site, _), v in z.groupby(["site", "event"]):
        x = v.iloc[0]
        gain = v[v.gain]
        fields = [
            "d1",
            "bulk",
            "layer",
            "raw1",
            "s1",
            "raw_s1",
            "gauge",
            "ds",
            "high",
            "snow",
            "temp",
        ]
        rows = json.loads(v[fields].to_json(orient="values", double_precision=8))
        items.append(
            {
                "site": site,
                "start": v.date.iloc[0].date().isoformat(),
                "gains": len(gain),
                "within": bool((gain.ds <= gain.gauge).all()),
                "cold": bool(gain.cold.all()),
                "rows": [
                    [
                        x.d0,
                        x.d0,
                        x.d0,
                        x.raw0,
                        x.s0,
                        x.raw_s0,
                        None,
                        None,
                        None,
                        None,
                        None,
                    ],
                    *rows,
                ],
            }
        )
    return sorted(items, key=lambda e: (e["start"], e["site"]), reverse=True)


def records(name):
    data = pd.read_csv(HERE / (name + ".csv"))
    if name == "days":
        data = data[
            (data.case == MAIN) & (data["mode"] == "D") & (data.shift_days == 0)
        ]
    return data.to_json(orient="records", double_precision=7)


if __name__ == "__main__":
    html = (HERE / "viewer.html").read_text()
    for key, value in {
        "THEME": (HERE.parents[3] / "tools/pages/theme.css").read_text(),
        "STYLE": (HERE.parent / "air/air.css").read_text(),
        "SITES": json.dumps(SITES.name.to_dict()),
        "DAYS": records("days"),
        "CONTRASTS": records("contrasts"),
        "EVENTS": json.dumps(
            histories(Path(sys.argv[1])), separators=(",", ":"), allow_nan=False
        ),
    }.items():
        html = html.replace("@@" + key + "@@", value)
    assert "@@" not in html
    (HERE / "mixing.html").write_text(html)
