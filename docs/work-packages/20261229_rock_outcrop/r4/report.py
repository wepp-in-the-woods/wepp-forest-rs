"""Build the offline report from verified R0 and R4 evidence."""

import base64
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def build(folder, dest):
    obs = pd.read_csv(HERE.parent / "r0/results/daily.csv", index_col="date")
    s = obs[["obs", "estimated", "use", "wepp_260430"]].copy()
    q = pd.read_csv(folder / "daily.csv.gz").pivot(
        index="date", columns="model", values="q"
    )
    assert s.index.equals(q.index)
    np.testing.assert_allclose(q.A, obs.GW8, rtol=1e-9)
    s = s.join(q)
    tables = {}
    for name in [
        "audit",
        "flood_scores",
        "low_weeks",
        "floods",
        "flow",
        "annual",
        "monthly",
        "sediment",
        "episodes",
        "limbs",
        "paired_events",
        "cost",
        "wet",
        "pairs",
        "cohorts",
    ]:
        df = pd.read_csv(folder / (name + (".csv.gz" if name == "monthly" else ".csv")))
        if name == "monthly":
            df = df[
                [
                    "year",
                    "model",
                    "month",
                    "close_mm",
                    "soil_change",
                    "mean_swe",
                    "et",
                    "surface",
                    "lateral",
                    "recharge",
                    "mean_gw",
                    "spring",
                    "spill_admitted",
                    "gauge",
                ]
            ]
        if name == "floods":
            assert len(df) == 600
            df = df[
                [
                    "model",
                    "date",
                    "pool",
                    "estimated",
                    "autumn",
                    "obs",
                    "same",
                    "best",
                    "lag",
                    "miss",
                    "obs7",
                    "sim7",
                    "obs3",
                    "sim3",
                    "mae",
                    "obs_days",
                    "sim_days",
                    "shape",
                    "rock",
                    "cut",
                    "surface",
                    "lateral",
                    "recharge",
                    "et",
                    "soil_change",
                    "gauge",
                ]
            ]
        tables[name] = json.loads(
            df.to_json(orient="split", index=False, double_precision=12)
        )
    data = {
        "tables": tables,
        "series": {
            k: json.loads(v.to_json(orient="values", double_precision=12))
            for k, v in s.reset_index().items()
        },
    }
    blob = gzip.compress(
        json.dumps(data, separators=(",", ":"), allow_nan=False).encode(), mtime=0
    )
    template = (HERE / "viewer.html").read_text()
    html = template.replace(
        "@@STYLE@@", (HERE.parents[3] / "tools/pages/theme.css").read_text()
    )
    for name, content in json.loads((HERE / "findings.json").read_text()).items():
        assert html.count("@@" + name + "@@") == 1
        html = html.replace("@@" + name + "@@", content)
    html = html.replace("@@DATA@@", base64.b64encode(blob).decode())
    assert "@@" not in html
    dest.write_text(html)


if __name__ == "__main__":
    build(
        Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "results",
        Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "cedar.html",
    )
