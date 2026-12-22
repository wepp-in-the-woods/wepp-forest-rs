"""Create the offline comparison from the verified tables."""

import json

from check import key
from matrix import BASE, BLENDS, HERE, LAWS, read


def numeric(row, fields):
    return [float(f"{float(row[f]):.10g}") for f in fields.split()]


def included(r):
    return r["blend"] in BLENDS and "0" not in key(r)[3:5]


def address(r):
    k = key(r)
    return "|".join((*k[:2], *k[3:5], *k[5:], k[2]))


samples = {key(r): r for r in read(HERE / "samples.csv")}
runs = {}
curves = {}
export = {}
for r in read(HERE / "balance.csv"):
    if included(r) and r["source"] == "1" and r["class"] == "3":
        export[key(r)] = float(r["out_kg"])
for r in read(HERE / "runs.csv"):
    if included(r):
        k = key(r)
        runs[address(r)] = [
            *numeric(
                r,
                "early_share tag_kg tag_mobile_kg left_kg p01_s p50_s peak_g_l quarter_end_s first_s",
            ),
            export[k] / float(r["tag_kg"]),
            *numeric(
                samples[k], "lower pooled upper lower32 pooled32 upper32 fixed untagged"
            ),
        ]
for r in read(HERE / "history.csv"):
    if included(r):
        curves.setdefault(address(r), []).append(
            numeric(r, "tag_kg feed_kg tag3 tag4 out3 left_kg")
        )
assert (
    len(runs) == 1728
    and len(curves) == 216
    and all(len(r) == 64 for r in curves.values())
)
[plateau] = read(HERE / "plateau.csv")
payload = [LAWS, BASE, runs, curves, numeric(plateau, "travel_s q_m3_s deposit_kg")]
prior = (HERE.parent / "20261222_mineral_fate/view.in").read_text()
header = (
    prior[: prior.index("const [rules,")]
    .replace("Where sediment goes as water recedes", "Which grains leave first?")
    .replace(
        "Controlled tests on two synthetic planes",
        "1641 · Steady sealed flow · Tagged deposit on an inert base",
    )
)
helpers = prior[prior.index("const el=") : prior.index("const names=")]
nav = prior[prior.index("const nav=") :]
template = (HERE / "view.js").read_text()
(HERE / "sorting.html").write_text(
    header
    + helpers
    + template.replace(
        "/*DATA*/", json.dumps(payload, allow_nan=False, separators=(",", ":"))
    )
    + nav
)
