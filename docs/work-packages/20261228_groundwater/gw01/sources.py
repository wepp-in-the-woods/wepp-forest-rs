"""Close every observed exchange by origin and class, then aggregate selected windows."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from check import table

COLS = [
    "reach",
    "year",
    "day",
    "step",
    "grain",
    "mode",
    "bed_h",
    "bed_c",
    "start_h",
    "side0",
    "start_c",
    "start_sh",
    "start_sc",
    "in_h",
    "side",
    "in_c",
    "in_sh",
    "in_sc",
    "cut0",
    "cut1",
    "reserve",
    "q",
    "fresh",
    "pickup_h",
    "pickup_c",
    "dep_h",
    "dep_c",
    "reject_h",
    "reject_c",
    "arrival",
    "fresh_dep",
    "recycle",
    "export_h",
    "export_c",
    "end_h",
    "end_c",
    "susp_h",
    "susp_c",
]
INDEX = ["case", "reach", "event", "comparison"]
MODES = ["history", "opening", "opening+input"]
FLUX = [
    "input_h",
    "input_c",
    "fresh",
    "pickup_h",
    "pickup_c",
    "dep_h",
    "dep_c",
    "arrival",
    "fresh_dep",
    "recycle",
    "dry",
    "reject_h",
    "reject_c",
    "export_h",
    "export_c",
    "bed_delta",
    "susp_delta",
]


def event(d):
    return np.select(
        [d.year == 1982, d.day <= 53, d.day <= 70, d.day <= 156],
        [7, 22, 23, 26],
        default=-1,
    )


def read(x, w, tag):
    case = x / ("trace-" + tag)
    prior = w / "K2power4" if tag == "K2-local" else x / ("pilot-" + tag)
    # Preserve six months after the last window. The last two December days
    # can differ when the forcing calendar is truncated at December 1986.
    ncheck = len(pd.date_range("1980-01-01", "1986-12-29"))
    budgets = [
        (v / "out/sediment_budget.csv").read_bytes().splitlines() for v in (case, prior)
    ]
    assert (
        len(budgets[0]) == 2558 and budgets[0][: ncheck + 1] == budgets[1][: ncheck + 1]
    )
    for name in ("chanwb", "chan.out", "ebe_pw0", "sediment.channel.daily", "chnwb"):
        left, right = [
            pd.read_parquet(table(folder, name), filters=[("year", "<=", 1986)])
            for folder in (case, prior)
        ]
        assert left.shape == right.shape and len(left) % 2557 == 0
        end = ncheck * (len(left) // 2557)
        assert left.iloc[:end].equals(right.iloc[:end]), (case, name)
    for i in range(ncheck + 1, len(budgets[0])):
        if budgets[0][i] != budgets[1][i]:
            print(
                tag,
                "tail",
                budgets[0][i].split(b",")[1],
                *(v[i].split(b",")[6] for v in budgets),
                flush=True,
            )
    data = pd.read_csv(case / "source.csv", header=None, names=COLS, engine="pyarrow")
    f = data.sort_values(["mode", "reach", "year", "day", "step", "grain"]).reset_index(
        drop=True
    )
    n = 1 if tag in ("D10-local", "Rule-local") else 3
    assert (
        len(f) == n * 4 * 33 * 144 * 5
        and np.isfinite(f.to_numpy()).all()
        and f.to_numpy().min() >= 0
    )
    assert not f.duplicated(COLS[:6]).any()
    f["event"] = event(f)
    assert f.event.min() > 0
    f["case"] = tag
    f["comparison"] = f["mode"].map(dict(enumerate(MODES)))
    f["bed_delta"] = f.end_h + f.end_c - f.bed_h - f.bed_c
    f["susp_delta"] = (
        f.susp_h + f.susp_c - f.start_h - f.start_sh - f.start_c - f.start_sc
    )
    f["dry"] = np.where(f.reserve == 0, f.dep_h + f.dep_c, 0.0)
    f["mass_error"] = 0.0

    def verify(left, right):
        error = np.abs(left - right)
        f["mass_error"] = np.maximum(f.mass_error, error)
        np.testing.assert_allclose(left, right, rtol=1e-12, atol=1e-9)

    for a in ["h", "c"]:
        f["input_" + a] = f["in_" + a] + f["in_s" + a]
        verify(f["bed_" + a] + f["dep_" + a], f["end_" + a] + f["pickup_" + a])
        verify(
            f["input_" + a]
            + f["start_" + a]
            + f["start_s" + a]
            + f["pickup_" + a]
            + (f.fresh if a == "c" else 0.0),
            f["dep_" + a] + f["export_" + a] + f["susp_" + a],
        )
    verify(
        f.dep_h + f.dep_c,
        f.reject_h + f.reject_c + f.arrival + f.fresh_dep + f.recycle + f.dry,
    )
    np.testing.assert_allclose(
        f.fresh.to_numpy().reshape(-1, 5).sum(axis=1) + f.cut0[::5],
        f.cut1[::5],
        atol=1e-8,
        rtol=1e-12,
    )
    assert (f.cut1 <= f.reserve).where(f.reserve > 0, True).all()
    h = f[f["mode"] == 0].copy()
    h["export"] = h.export_h + h.export_c
    h["deposited"] = h.dep_h + h.dep_c
    h["released"] = h.pickup_h + h.pickup_c
    h["stock"] = h.end_h + h.end_c
    # For each accepted day, compare the instrumented intervals to the shipped report.
    hist = pd.read_parquet(table(case, "sediment.channel.daily")).set_index(
        ["wepp_id", "year", "julian"]
    )
    groups = ["reach", "year", "day"]
    days = h.groupby(groups)[["export", "deposited", "released"]].sum()
    days["stock"] = h[h.step == 143].groupby(groups).stock.sum()
    np.testing.assert_allclose(
        days,
        hist.loc[
            days.index,
            [
                "sediment_export_kg",
                "bed_deposition_kg",
                "bed_remobilization_kg",
                "bed_storage_end_kg",
            ],
        ],
        rtol=1e-11,
        atol=1e-8,
    )
    f["opening"] = f.bed_h + f.bed_c
    f["remaining"] = (f.reserve - f.cut1).where(f.reserve > 0)
    grain = f.groupby(INDEX + ["grain"])[FLUX].sum().reset_index()
    grain.grain += 1
    g = f.groupby(INDEX)
    out = g[FLUX].sum()
    out["max_error"] = g.mass_error.max()
    out["q_max_m3_s"] = g.q.max()
    out["cut_start"] = g.cut0.first()
    out["cut_end"] = g.cut1.last()
    out["min_remaining"] = g.remaining.min()
    out["opening_kg"] = (
        f.groupby(INDEX + ["grain"]).opening.first().groupby(level=INDEX).sum()
    )
    print(tag, len(f), f.mass_error.max(), flush=True)
    return out.reset_index(), grain


def main(x, w, dest):
    out, grain = zip(
        *(
            read(x, w, t)
            for t in ["D10-local", "D10-zero", "Rule-local", "Rule-zero", "K2-local"]
        )
    )

    def save(f, name):
        f.to_csv(dest / (name + ".csv"), index=False, float_format="%.12g")

    g = pd.concat(out, ignore_index=True)
    h = pd.concat(grain, ignore_index=True)
    for tag, anchor in [
        ("D10-zero", "D10-local"),
        ("Rule-zero", "Rule-local"),
        ("K2-local", "D10-local"),
    ]:
        base = h[h.case == anchor]
        matched = h[(h.case == tag) & (h.comparison == "opening+input")]
        for col in ["input_h", "input_c"]:
            np.testing.assert_array_equal(matched[col], base[col])
        if tag == "K2-local":
            np.testing.assert_array_equal(
                g.loc[(g.case == tag) & (g.comparison == "history"), "q_max_m3_s"],
                g.loc[g.case == anchor, "q_max_m3_s"],
            )
    save(g, "sources")
    save(h, "grains")
    p = pd.read_csv(x / "code/sections.csv")
    assert len(p) == 5 * 2 * 33 * 144 * 3
    p["event"] = event(p)
    keys = ["case", "reach", "event", "sections"]
    response = p.groupby(keys)[
        ["base", "fresh", "pickup", "deposit", "rejected", "export", "expected"]
    ].sum()
    response["max_error"] = p.closure.abs().groupby([p[c] for c in keys]).max()
    compare = response.xs("one", level="sections")
    actual = (
        g[(g.comparison == "history") & g.reach.isin([739, 759])]
        .set_index(keys[:3])
        .loc[compare.index]
    )
    for a, b in [
        ("fresh", "fresh"),
        ("export", "export"),
        ("deposit", "dep"),
        ("pickup", "pickup"),
        ("rejected", "reject"),
    ]:
        y = actual.fresh if b == "fresh" else actual[b + "_h"] + actual[b + "_c"]
        np.testing.assert_allclose(compare[a], y, rtol=1e-9, atol=1e-8)
    save(response.reset_index(), "sections")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
