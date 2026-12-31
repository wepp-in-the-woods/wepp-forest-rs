"""Build the self-contained R3 report from frozen tables only."""

import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def build(path, dest):
    first = HERE.parent / "r1/results"
    root = HERE.parent / "r0/results"

    def local(name):
        return pd.read_csv(
            path
            / (name + ".csv" + (".gz" if name in ("hills", "ofes", "daily") else ""))
        )

    use = ["annual", "autumn", *pd.read_csv(root / "events.csv").query("autumn").date]
    daily = local("daily")
    t = local("decisions")
    selections = t.groupby(["selected", "disturbed"]).size().reset_index(name="count")
    checks = local("verification")
    hills = local("hills")
    units = local("ofes")
    labels = [
        "hill",
        "arm",
        "period",
        "area",
        "rock_m2",
        "role",
        "surface",
        "lateral",
        "recharge",
        "incident",
        "rock_energy",
        "exposed_index",
    ]
    fluxes = [k + "_" + j for k in ["I", "L", "E"] for j in ["det", "dep", "export"]]
    labels += fluxes + ["L_splash", "E_splash"]
    overview = local("groups")
    eligible = hills[(hills.arm == "D0") & (hills.period == "annual")]
    assert len(checks) == 170 and len(eligible) == 102
    data = {
        "summary": overview[overview.period.isin(use)],
        "hills": hills[hills.period.isin(use)][labels],
        "ofes": units[units.period.isin(use)].drop(columns=["role"]),
        "segments": pd.read_csv(first / "ofes.csv")[
            [
                "hill",
                "ofe",
                "topaz",
                "specialization",
                "length_m",
                "slope_pct",
                "mode",
                "mapped_rock",
                "share",
            ]
        ],
        "daily": daily[["date", "arm", "surface", "lateral", "incident", *fluxes]],
        "trials": local("isolation").drop(columns="sha"),
        "storms": pd.read_csv(root / "events.csv").query("autumn")[
            ["date", "estimated", "obs_mm", "first", "last"]
        ],
        "cover": pd.read_csv(first / "cover_summary.csv").query('group!="incomplete"'),
        "nlcd": pd.concat(
            [
                pd.read_csv(first / (basin + "_nlcd.csv")).query('group=="dominant"')
                for basin in ["blackwood", "cedar"]
            ]
        ),
        "selection": selections,
        "lookup": local("lookup"),
        "positive": local("positive"),
        "r2": pd.read_csv(HERE.parent / "r2/results/groups.csv").query(
            'group=="candidate" and period=="annual"'
        )[["arm", "sediment"]],
        "checks": checks[
            [
                "arm",
                "hill",
                "ground_min",
                "ground_max",
                "canopy_min",
                "canopy_max",
                "rill_min",
                "rill_max",
            ]
        ],
    }
    packed = {
        k: json.loads(t.to_json(orient="split", index=False, double_precision=8))
        for k, t in data.items()
    }
    blob = gzip.compress(
        json.dumps(packed, allow_nan=False, separators=(",", ":")).encode(),
        compresslevel=6,
        mtime=0,
    )
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    dest.write_text(
        (HERE / "viewer.html")
        .read_text()
        .replace("@@STYLE@@", theme)
        .replace("@@DATA@@", base64.b64encode(blob).decode())
    )


if __name__ == "__main__":
    build(
        Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "results",
        Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "armor.html",
    )
