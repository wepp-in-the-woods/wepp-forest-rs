"""Generate the single-file offline comparison from committed study results."""

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / (name + ".csv")).open() as f:
        yield from csv.DictReader(f)


def numbers(r, fields):
    return [float(f"{float(r[k]):.9g}") if r[k] else None for k in fields.split()]


def build():
    waves = defaultdict(dict)

    def key(r):
        name = r["id"] + r["forcing"] + ("A" if r["aligned"] == "true" else "")
        return ",".join([name, r["n"], r["c"]])

    for r in read("totals"):
        waves[key(r)][r["mode"]] = [
            numbers(
                r,
                "mean_L1 potential_kg exposure_m2s switches abs_section_error_kg mean_early_m3",
            ),
            [],
        ]
    for r in read("sections"):
        waves[key(r)][r["mode"]][1].append(
            numbers(
                r,
                "potential_kg exposure_m2s L1 early_m3 peak_m3_s first_positive_end_s clear_det_kg loaded_dep_kg",
            )
        )
    ref = defaultdict(list)
    for r in read("reference"):
        ref[r["id"] + r["forcing"]].append(numbers(r, "potential_kg exposure_m2s"))
    flume = defaultdict(lambda: defaultdict(list))
    for r in read("hydrographs"):
        flume[r["law"]][r["method"] + r["per_reach"]].append(
            round(1000 * float(r["q_m2_s"]), 9)
        )
    patch = defaultdict(dict)
    for r in read("patches"):
        patch[",".join(r[k] for k in ["grade", "profile", "soil", "supply", "n"])][
            r["order"]
        ] = numbers(
            r, "out_m3 peak_L_min centroid_min first_min reentered_m3 SL_h SL_hFr2"
        )
    field = defaultdict(list)
    for r in read("paired"):
        vals = [
            float(r[k]) * 60 / float(r["common_s"])
            for k in ["L15", "L30", "L45", "g15", "g30", "g45"]
        ]
        for b in ("All", r["bordered"]):
            for window in ["common"] + (["480"] if r["common_s"] == "480" else []):
                field[",".join([r["site"], b, window])].append(vals)
    summaries = {
        k: [len(v), *[round(median(x), 3) for x in zip(*v)]] for k, v in field.items()
    }
    cost = defaultdict(dict)
    for r in read("scores"):
        cost[r["series"] + r["id"]][r["build"]] = numbers(
            r, "median_ratio median_s cpu_s peak_KiB"
        )
    data = json.dumps(
        [waves, ref, flume, patch, summaries, cost],
        allow_nan=False,
        separators=(",", ":"),
    )
    page = (HERE / "view.in").read_text().replace("/*DATA*/", data)
    (HERE / "study.html").write_text(page)


if __name__ == "__main__":
    build()
