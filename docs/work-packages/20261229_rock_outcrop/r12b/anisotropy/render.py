"""Assemble one downloadable, entirely local interactive comparison."""

import json
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
names = ["10_1", "30_1", "30_3"]


def load(name):
    return pd.read_csv(here / "results" / (name + ".csv"))


def clean(frame):
    return json.loads(frame.to_json(orient="records", double_precision=9))


def build():
    assert sorted(load("scores").model.tolist()) == names
    assert len(set(load("audit").water_sha256)) == 3
    data = {
        key: clean(load(key))
        for key in [
            "groups",
            "effects",
            "composite",
            "scores",
            "paired",
            "annual",
            "audit",
            "seasons",
        ]
    }
    series = load("process_windows")
    data["samples"] = clean(
        series[
            [
                "period",
                "first",
                "last",
                "model",
                "ET",
                "plant",
                "store",
                "surface",
                "lateral",
                "base",
                "recharge",
                "seep",
                "gauge",
                "groundwater",
            ]
        ]
    )
    monthly = load("monthly")
    events = load("events")
    weeks = load("weeks")
    data["monthly"] = [
        clean(
            monthly[monthly.model == a]
            .set_index("month")
            .loc[
                [10, 11, 12, *range(1, 10)],
                [
                    "q",
                    "obs",
                    "surface",
                    "lateral",
                    "store",
                    "base",
                    "spill",
                    "recharge",
                    "P",
                    "swe",
                    "ET",
                ],
            ]
        )
        for a in names
    ]
    data["floods"] = []
    for day, rows in events.groupby("date"):
        week = weeks[weeks.peak_date == day]
        assert len(week) == 21 and rows.model.tolist() == names
        data["floods"].append(
            {
                "date": day,
                "estimated": int(rows.estimated.iloc[0]),
                "days": week.date.unique().tolist(),
                "stats": clean(
                    rows[
                        [
                            "same",
                            "obs",
                            "gauge",
                            "obs_mm",
                            "mae",
                            "lag",
                            "sim3",
                            "obs3",
                            "miss",
                            "surface",
                            "lateral",
                            "base",
                            "spill",
                            "routing",
                            "space",
                            "soil_change",
                            "P",
                            "liquid",
                            "ET",
                            "recharge",
                            "seep",
                            "snow_change",
                        ]
                    ]
                ),
                "runs": [
                    clean(
                        week[week.model == m][
                            [
                                "obs",
                                "estimated",
                                "q",
                                "surface",
                                "lateral",
                                "base",
                                "spill",
                                "gauge",
                                "store",
                                "remaining",
                                "P",
                                "recharge",
                                "swe",
                            ]
                        ]
                    )
                    for m in names
                ],
            }
        )
    assert len(data["floods"]) == 100
    html = (here / "viewer.html").read_text()
    for k, v in [
        ("THEME", Path("tools/pages/theme.css").read_text()),
        ("DATA", json.dumps(data, separators=(",", ":"), allow_nan=False)),
    ]:
        html = html.replace("@@" + k + "@@", v)
    assert "@@" not in html
    (here / "cedar-anisotropy.html").write_text(html)


if __name__ == "__main__":
    build()
