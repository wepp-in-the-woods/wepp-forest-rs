"""Render the continuous H–P histories and comparative evidence without network dependencies."""

import json
import sys
from pathlib import Path

import pandas as pd
from measure_surface import EVAL, HERE, SITES


def records(name, fields=None):
    data = pd.read_csv(HERE / (name + ".csv"))
    if fields:
        data = data[fields]
    return data.to_json(orient="records", double_precision=7)


def daily(work, site):
    z = pd.read_parquet(work / f"{site}-hp-daily.parquet").loc[EVAL]
    order = [
        z.obs.d,
        z.creep.d,
        z.strain.d,
        z.burial.d,
        z.obs.s,
        z.creep.s,
        z.strain.top_s,
        z.burial.top_s,
        z.strain.temp,
        z.burial.temp,
        z.creep.snow,
        z.creep.melt_mm,
    ]
    return pd.concat(order, axis=1).to_json(
        orient="values", date_format="iso", double_precision=5
    )


if __name__ == "__main__":
    work = Path(sys.argv[1])
    html = (HERE / "viewer.html").read_text()
    for key, value in {
        "THEME": (HERE.parents[3] / "tools/pages/theme.css").read_text(),
        "STYLE": (HERE.parent / "air/air.css").read_text(),
        "SITES": json.dumps(SITES.name.to_dict()),
        "EVENTS": records(
            "events",
            [
                "site",
                "start",
                "end",
                "year",
                "gains",
                "cold",
                "within",
                "obs_end",
                "strain_end",
                "creep_end",
            ],
        ),
        "DATA": "{" + ",".join(f'"{s}":' + daily(work, s) for s in SITES.index) + "}",
        "RESULTS": records("contrasts"),
        "BUDGET": records("budget"),
        "DEPTH": records("depth"),
    }.items():
        html = html.replace("@@" + key + "@@", value)
    assert "@@" not in html
    (HERE / "surface.html").write_text(html)
