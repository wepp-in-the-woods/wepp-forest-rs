"""Embed observed and experimental time series by survey interval."""

import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd
from heat import CASES, ROOT


def data(work):
    payload = {}
    for name in [
        "flux",
        "skin",
        "counts",
        "intervals",
        "uncertainty",
        "winters",
        "storms",
    ]:
        frame = pd.read_csv(ROOT / (name + ".csv"))
        if name == "uncertainty":
            frame = frame[frame.term == "lw_bias"]
        if name == "storms":
            frame = frame[frame.relative_error <= 0.10]
        if name == "winters":
            frame = frame[frame.case == "hourly"][
                ["season", "sample", "lw_bias", "lw_ref", "lw_model", "hours"]
            ]
        payload[name] = json.loads(frame.to_json(orient="records", double_precision=6))
    common = [
        "depth",
        "air",
        "skin",
        "skin_ok",
        "sw",
        "albedo",
        "lw",
        "cloud",
        "lw_emp",
        "lw_ref",
        "rain",
        "snow",
        "q1",
        "q5",
    ]
    case_fields = [
        "bulk_swe",
        "bulk_out",
        "bulk_temp",
        "h",
        "solar",
        "absorbed",
        "lw_gap",
        "low",
        "high",
        "stress_lower",
        "stress_upper",
    ]
    cases = [pd.read_parquet(work / (case + ".parquet")) for case in CASES]
    matrix = pd.concat(
        [
            cases[0][common],
            *[
                x[case_fields].add_prefix(c + "_")
                for c, x in zip(CASES, cases, strict=True)
            ],
        ],
        axis=1,
    )
    payload["fields"] = list(matrix)
    for interval in payload["intervals"]:
        if interval["case"] != "hourly":
            continue
        v = matrix.loc[interval["start"] : interval["end"]].iloc[1:]
        assert len(v) == interval["hours"]
        raw = v.to_json(orient="values", date_format="iso", double_precision=5).encode()
        interval["series"] = base64.b64encode(gzip.compress(raw, mtime=0)).decode()
    return json.dumps(payload, separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    s = (ROOT / "viewer.html").read_text()
    s = s.replace("@@THEME@@", (ROOT.parents[3] / "tools/pages/theme.css").read_text())
    s = s.replace("@@CSS@@", (ROOT.parent / "air/air.css").read_text())
    (ROOT / "radiation.html").write_text(s.replace("@@DATA@@", data(Path(sys.argv[1]))))
