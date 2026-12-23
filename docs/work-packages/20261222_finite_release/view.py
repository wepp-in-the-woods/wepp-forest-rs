"""Render an offline comparison with the preceding study's style and navigation."""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "20261222_mineral_fate"


def read(name):
    with (HERE / (name + ".csv")).open() as f:
        for r in csv.DictReader(f):
            if r.get("rule") != "Passive":
                yield r


def key(r):
    return "|".join(r[k] for k in ["id", "loss", "sequence", "n", "c", "strip"])


def take(r, fields):
    return [float(r[k]) for k in fields.split()]


data = {}
labels = {}
for r in read("results"):
    k = key(r)
    loss = {
        "pond": "100 mm + storage",
        "deep": "100 mm",
        "intake": "Limited intake",
        "both": "Limited + storage",
        "storage": "Storage only",
        "sealed": "Sealed",
    }[r["loss"]]
    seq = {
        "short": "Short",
        "late": "Long",
        "patch": "Clear patch",
        "clear": "Clean · short",
        "clear8": "Clean · long",
        "clear0": "Clean · continuous",
    }[r["sequence"]]
    labels[k] = (
        f"{r['id']} · {loss} · {seq} · {r['n']} strips · C {r['c']}"
        if r["strip"] == "0"
        else f"1641 · Isolated strip {r['strip']} of 256"
    )
    a = (
        data.setdefault(k, {})
        .setdefault(r["erosion"], {})
        .setdefault(r["rule"], {"phases": [], "sources": [0.0] * 3, "bins": [0.0] * 5})
    )
    a["phases"].append(
        take(
            r, "end_s water_m3 out_kg release_stranded_kg stranded_kg mobile_kg held_kg"
        )
    )
    if r["phase"] == "tail":
        a["totals"] = take(
            r,
            "det_kg out_kg dep_kg release_stranded_kg stranded_kg peak_ratio peak_exit p50_s last_s end_s",
        )
for r in read("balance"):
    a = data[key(r)][r["erosion"]][r["rule"]]
    a["sources"][int(r["origin"]) - 1] += float(r["out_kg"])
    a["bins"][int(r["class"]) - 1] += float(r["out_kg"])
for r in read("peaks"):
    data[key(r)][r["erosion"]][r["rule"]]["peak"] = take(
        r, "peak_s peak_strip stock_kg water_m3"
    )


def rows(name, keys, fields):
    return [[*(r[k] for k in keys.split()), *take(r, fields)] for r in read(name)]


flush = rows("flush", "sequence rule", "n c water_m3 out_kg release_stranded_kg")
controls = rows("controls", "rule test", "parts release_kg fresh_kg closing_kg")
gaps = {}
for file in ["refinement", "gross"]:
    for r in read(file):
        k = tuple(
            r[f] for f in ["axis", "erosion", "rule", "n", "c", "next_n", "next_c"]
        )
        gaps.setdefault(k, []).append(float(r["max_gap_kg"]))
prior = (OLD / "view.in").read_text()
header = prior[: prior.index("const [rules,")].replace(
    "Where sediment goes as water recedes", "How much sediment returns to flow?"
)
helpers = prior[prior.index("const el=") : prior.index("const names=")]
nav = prior[prior.index("const nav=") :]
payload = [
    list(labels.items()),
    data,
    controls,
    flush,
    [[*k, *g] for k, g in gaps.items()],
]
(HERE / "release.html").write_text(
    header
    + helpers
    + (HERE / "view.js")
    .read_text()
    .replace("/*DATA*/", json.dumps(payload, separators=(",", ":"), allow_nan=False))
    + nav
)
