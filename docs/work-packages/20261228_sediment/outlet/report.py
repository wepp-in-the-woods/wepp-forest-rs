"""Generate the standalone outlet calibration report from the deposited tables."""

import csv
import json
from pathlib import Path

here = Path(__file__).resolve().parent


def rows(name):
    with (here / "results" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def build():
    data = {
        name: rows(name)
        for name in (
            "scores",
            "water",
            "budgets",
            "events",
            "stores",
            "annual",
            "timing",
        )
    }
    with (here / "grid.csv").open() as f:
        grid = list(csv.DictReader(f))
    base = data["water"][0]["run"]
    data["base"] = base
    data["grid"] = {
        row["run"] if row["run"] != "control" else base: row for row in grid
    }
    data["days"] = {}
    for m, q in zip(rows("daily"), rows("flows"), strict=True):
        assert m["date"] == q["date"]
        if m["event"] == "0":
            continue
        day = {k: float(v) / 1000 for k, v in m.items() if k not in ("date", "event")}
        day.update(date=m["date"], flow=float(q["observed"]), sim=float(q[base]))
        data["days"].setdefault(m["event"], []).append(day)
    assert len(data["days"]) == 36 and sum(map(len, data["days"].values())) == 282
    data["csv"] = (here / "results/scores.csv").read_text()
    report = (
        (here / "viewer.html")
        .read_text()
        .replace("__THEME__", (here.parents[3] / "tools/pages/theme.css").read_text())
        .replace("__DATA__", json.dumps(data, separators=(",", ":"), allow_nan=False))
    )
    (here / "outlet.html").write_text(report)


if __name__ == "__main__":
    build()
