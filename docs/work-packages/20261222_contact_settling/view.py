"""Pack selected experiment tables into a standalone, local comparison."""

import csv
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(name):
    with (HERE / (name + ".csv")).open() as f:
        yield from csv.DictReader(f)


def series(name, keys, vals):
    return {
        ",".join(r[k] for k in keys.split()): [float(r[k]) for k in vals.split()]
        for r in rows(name)
    }


def render():
    outcome = "det_kg dep_kg export_kg mobile_kg first_dep_kg"
    phase = series("phase", "n loaded phase method", outcome)
    trial = series("events", "id n c route loaded method panels", outcome)
    timing = series("arrival", "id n route loaded age", "det_kg dep_kg")
    history = defaultdict(lambda: [0.0] * 8)
    for r in rows("histories"):
        for ofe in ("0", r["ofe"]):
            history[r["deck"] + "," + ofe][int(r["mode"])] += float(r["bed_kg"])
    perf = series("scores", "deck mode", "median_s native_ratio vs_reuse")
    values = json.dumps(
        [phase, trial, timing, history, perf], separators=(",", ":"), allow_nan=False
    )
    (HERE / "contact.html").write_text(
        (HERE / "view.in").read_text().replace("/*DATA*/", values)
    )


if __name__ == "__main__":
    render()
