"""Package the dry hours, station endpoints and all figures in an offline report."""

import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd
from stations import HERE

COLUMNS = {
    "wteq": "pillow_mm",
    "station_c": "station_air_c",
    "temp": "air_c",
    "end_c": "bulk_c",
    "feedback_c": "trial_c",
    "signed": "signed_mm",
    "release": "release_mm",
    "feedback": "trial_release_mm",
    "s1": "swe_mm",
    "feedback_swe": "trial_swe_mm",
    "avg": "midpoint_c",
    "solar": "solar_mm",
    "thermal": "air_mm",
    "cloud_loss": "cloud_mm",
    "forced": "wind_dew_mm",
    "sheltered": "canopy_mm",
    "WTEQ_qc": "swe_qc",
    "TOBS_qc": "air_qc",
    "WTEQ_qa": "swe_qa",
    "TOBS_qa": "air_qa",
    "dew": "dew_c",
    "wind": "wind_m_s",
    "pre_c": "pre_melt_c",
    "h4": "h4_c",
    "ice_c": "opening_ice_c",
}


def hours(work):
    z = pd.read_parquet(work / "hours.parquet")
    packed = {}
    for (site, event), v in z.groupby(["site", "event"]):
        payload = v[list(COLUMNS)].to_json(
            orient="values", date_format="iso", double_precision=5
        )
        data = gzip.compress(payload.encode(), mtime=0)
        packed[f"{site}/{event}"] = base64.b64encode(data).decode()
    return json.dumps(packed, separators=(",", ":"))


if __name__ == "__main__":
    html = (HERE / "viewer.html").read_text()
    events = pd.read_csv(HERE / "events.csv")
    keep = [
        "site",
        "event",
        "first",
        "end",
        "hours",
        "opening",
        "obs_open",
        "obs_loss",
        "release",
        "error",
        "feedback",
        "cold",
        "within",
        "verified_hourly",
        "strict",
        "at_or_below",
        "year",
        "air_hours",
        "swe_hours",
        "cold_melt",
        "ice_c",
    ]
    for k, v in {
        "THEME": (HERE.parents[3] / "tools/pages/theme.css").read_text(),
        "STYLE": (HERE.parent / "air/air.css").read_text(),
        "FIELDS": json.dumps(list(COLUMNS.values())),
        "EVENTS": events[keep].to_json(orient="records", double_precision=6),
        "SCORES": pd.read_csv(HERE / "summary.csv").to_json(
            orient="records", double_precision=6
        ),
        "MONTHS": pd.read_csv(HERE / "months.csv").to_json(
            orient="records", double_precision=6
        ),
        "DATA": hours(Path(sys.argv[1])),
    }.items():
        html = html.replace("@@" + k + "@@", v)
    assert "@@" not in html
    (HERE / "melt.html").write_text(html)
