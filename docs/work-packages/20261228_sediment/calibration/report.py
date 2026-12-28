"""Assemble a standalone interactive comparison from the completed calibration."""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(name):
    with (HERE / name).open() as file:
        return list(csv.DictReader(file))


def main():
    scores = rows("results/scores.csv")
    grid = rows("grid.csv")
    assert {s["run"] for s in scores} == {"F", *(r["run"] for r in grid)}
    daily = rows("results/daily.csv")
    days = {r["event"]: [] for r in rows("results/events.csv")}
    names = [x["run"] for x in scores]
    for r in daily:
        if r["event"] != "0":
            days[r["event"]].append(
                [r["date"], *[float(r[k]) / 1000 for k in ["observed", *names]]]
            )
    assert sum(map(len, days.values())) == 282 and len(days) == 36
    data = {
        "scores": scores,
        "grid": grid,
        "days": days,
        "names": names,
        "events": rows("results/events.csv"),
        "budget": [r for r in rows("results/budgets.csv") if r["period"] == "all"],
    }
    template = (HERE / "viewer.html").read_text()
    html = template.replace(
        "__THEME__", (HERE.parents[3] / "tools/pages/theme.css").read_text()
    )
    html = html.replace("__DATA__", json.dumps(data, separators=(",", ":")))
    html = html.replace(
        "__CSV__", json.dumps((HERE / "results/scores.csv").read_text())
    )
    (HERE / "delivery.html").write_text(html)


if __name__ == "__main__":
    main()
