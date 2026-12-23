"""Build a single-file, offline comparison from the eight saved tables."""

import json

from sweep import HERE, RULES, read

planes = {}
labels = {}
local = {}


def case(r):
    return "|".join(r[x] for x in ("id", "loss", "sequence", "n", "c"))


def record(r):
    return planes[case(r)][r["erosion"]][r["rule"]]


def numeric(r, fields):
    return {k: float(r[k]) for k in fields.split()}


for r in read(HERE / "results.csv"):
    if r["phase"] != "tail":
        continue
    values = numeric(
        r,
        "end_s water_m3 input_kg det_kg out_kg dep_kg mobile_kg stranded_kg held_kg release_held_kg release_stranded_kg dense_kg peak_ratio peak_exit peak_held p50_s last_s",
    )
    if r["strip"] != "0":
        local.setdefault(r["strip"], {})[r["rule"]] = values
        continue
    name = case(r)
    loss = {
        "pond": "100 mm + storage",
        "deep": "100 mm",
        "sealed": "Sealed",
        "storage": "Storage",
        "both": "Limited + storage",
        "intake": "Limited intake",
    }[r["loss"]]
    labels[name] = (
        f"{r['id']} · {loss} · {r['sequence']} · {r['n']} strips · C {r['c']}"
    )
    values["source"] = [[0.0] * 6 for _ in range(3)]
    values["history"] = [[0.0] * 5]
    planes.setdefault(name, {}).setdefault(r["erosion"], {})[r["rule"]] = values
for r in read(HERE / "balance.csv"):
    if r["phase"] != "tail" or r["strip"] != "0":
        continue
    s = record(r)["source"][int(r["origin"]) - 1]
    for i, k in enumerate(
        (
            "input_kg",
            "det_kg",
            "out_kg",
            "dep_kg",
            "stranded_kg",
            "held_kg",
            "mobile_kg",
        )
    ):
        s[max(0, i - 1)] += float(r[k])
for r in read(HERE / "peaks.csv"):
    if r["phase"] == "tail" and r["strip"] == "0":
        record(r)["peak"] = numeric(
            r, "peak_s peak_strip dry empty water_m3 release_kg stock_kg"
        )
for r in read(HERE / "paired.csv"):
    record(r)["delta"] = float(r["max_out_gap_kg"])
for r in read(HERE / "history.csv"):
    if r["strip"] == "0":
        record(r)["history"].append(
            [
                float(f"{float(r[k]):.8g}")
                for k in ("end_s", "out_kg", "dep_kg", "held_kg", "stranded_kg")
            ]
        )
diffs = []
for r in read(HERE / "refinement.csv"):
    if r["quantity"] == "out":
        diffs.append(
            [
                r["axis"],
                r["erosion"],
                r["rule"],
                r["n"],
                r["c"],
                r["next_n"],
                r["next_c"],
                float(r["max_gap_kg"]),
                float(r["end_delta_kg"]),
            ]
        )
    else:
        diffs[-1].append(float(r["max_gap_kg"]))
data = [RULES, list(labels.items()), planes, local, diffs]
(HERE / "fate.html").write_text(
    (HERE / "view.in")
    .read_text()
    .replace("/*DATA*/", json.dumps(data, separators=(",", ":"), allow_nan=False))
)
