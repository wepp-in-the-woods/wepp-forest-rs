"""Bundle the reduced tables and a compact volume trace for offline viewing."""

import base64
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from run import HERE, read


def rows(d):
    return json.loads(d.to_json(orient="records", double_precision=8))


def load(out, name):
    return pd.read_csv(
        out
        / (
            name + ".csv.gz"
            if name in ["ofes", "events", "hours", "cells", "days"]
            else name + ".csv"
        )
    )


def build(out, dest):
    r0 = HERE.parent / "r0/results"
    data = {k: rows(load(out, k)) for k in ("forks", "pulses", "means", "groups")}
    ev = pd.read_csv(r0 / "events.csv").query("autumn")
    data["windows"] = rows(ev)
    data["usgs"] = rows(
        pd.read_csv(r0 / "daily.csv").query("use")[["date", "obs", "estimated", "GW8"]]
    )
    data["cases"] = rows(
        load(out, "cases").query("arm=='B'")[["hill", "area", "role", "ofes"]]
    )
    data["contacts"] = rows(read("contacts")[["hill", "ofe"]])
    data["events"] = rows(
        load(out, "events")[
            [
                "hill",
                "arm",
                "event",
                "surface",
                "lateral",
                "recharge",
                "peak",
                "intake",
                "generated",
                "rock",
                "cut",
                "pore",
                "sediment",
                "opening",
                "closing",
            ]
        ]
    )
    data["prev"] = rows(read("events")[["hill", "event", "surface_A", "lateral_A"]])
    data["days"] = rows(
        load(out, "days")[
            [
                "hill",
                "arm",
                "date",
                "quick",
                "surface",
                "lateral",
                "recharge",
                "ice",
                "snow",
            ]
        ]
    )
    geo = load(out, "ofes")
    data["geo"] = rows(geo)
    data["trace"] = {}
    for kind, fields in [
        (
            "hours",
            "net rock runon returned intake reinfil excess incoming cut pore out side deep end film soil_et",
        ),
        ("cells", "start rain credit percolation side end ice"),
    ]:
        fields = fields.split()
        data[kind] = fields
        for (hill, year, arm, j), part in load(out, kind).groupby(
            ["hill", "year", "arm", "ofe"]
        ):
            key = f"{hill}-{year}-{arm}-{j}"
            item = data["trace"].setdefault(key, {})
            ofe = geo[(geo.hill == hill) & (geo.arm == arm) & (geo.ofe == j)].iloc[0]
            area = ofe.area
            if kind == "cells":
                part = part.sort_values(["doy", "h", "layer"])
                item["depths"] = np.round(
                    part.iloc[: part.layer.nunique()].dz.cumsum().values * 1000, 1
                ).tolist()
                area *= ofe.f
            assert len(part) == 168 * (1 if kind == "hours" else len(item["depths"]))
            item[kind] = np.round(part[fields].to_numpy() * area, 8).tolist()
    blob = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
    encoded = base64.b64encode(gzip.compress(blob, mtime=0, compresslevel=6)).decode()
    dest.write_text(
        (HERE / "viewer.html")
        .read_text()
        .replace("@@STYLE@@", (HERE.parents[3] / "tools/pages/theme.css").read_text())
        .replace("@@DATA@@", encoded)
    )


if __name__ == "__main__":
    build(
        Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "results",
        Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "transfers.html",
    )
