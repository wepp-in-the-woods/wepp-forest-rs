"""Reduce full scratch histories and check local and terminal ledgers by volume."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from run import HERE, read, sha
from tagged import TARGETS

cal = pd.date_range("1980-01-01", "2003-12-31")
autumn = pd.read_csv(HERE.parent / "r0/results/events.csv").query("autumn")
weeks = autumn.first_index.values[:, None] - 1 + np.arange(7)
eval_slice = slice(cal.get_loc("1982-01-01"), None)
targets = autumn[autumn.date.isin(["1994-10-27", "1999-11-25"])]
dates = targets.first_index.values[:, None] - 1 + np.arange(7)
water = [
    "area",
    "f",
    "liquid",
    "net",
    "rock",
    "intake",
    "reinfil",
    "excess",
    "runon",
    "incoming",
    "cut",
    "pore",
    "out",
    "side",
    "deep",
    "et",
    "start",
    "end",
    "ice",
    "snow",
    "film",
    "transit",
    "residual",
    "canopy",
    "thaw",
    "soil_et",
]
terminal = [
    "surface",
    "lateral",
    "recharge",
    "detachment",
    "deposition",
    "sediment",
    "completed",
]
hour = [
    "year",
    "doy",
    "ofe",
    "h",
    "net",
    "rock",
    "runon",
    "returned",
    "intake",
    "reinfil",
    "excess",
    "incoming",
    "cut",
    "pore",
    "out",
    "side",
    "deep",
    "end",
    "film",
    "soil_et",
]
cell = [
    "year",
    "doy",
    "ofe",
    "h",
    "layer",
    "dz",
    "start",
    "rain",
    "credit",
    "percolation",
    "side",
    "end",
    "ice",
    "wp",
]
local = [
    "liquid",
    "net",
    "rock",
    "intake",
    "reinfil",
    "excess",
    "runon",
    "incoming",
    "cut",
    "pore",
    "out",
    "side",
    "deep",
    "et",
    "soil_et",
]
terms = [
    "surface",
    "lateral",
    "recharge",
    "quick",
    "sediment",
    "detachment",
    "deposition",
]


def raw(path, n):
    w = np.fromfile(path / "water", "<f8").reshape(len(cal), n, len(water))
    t = np.fromfile(path / "terminal", "<f8").reshape(len(cal), len(terminal))
    return dict(zip(water, w.transpose(2, 0, 1))), dict(zip(terminal, t.T))


def extract(lines, kind, fields):
    rows = np.fromstring(
        ",".join(x[len(kind) + 1 :] for x in lines if x.startswith(kind + ",")), sep=","
    )
    return pd.DataFrame(rows.reshape(-1, len(fields)), columns=fields)


def stats(t, w):
    area = w["area"][0]
    total = area.sum()
    v = {k: x / total * 1000 for k, x in t.items() if k in terms}
    for k in ("sediment", "detachment", "deposition"):
        v[k] = t[k]
    v["quick"] = v["surface"] + v["lateral"]
    for k in local + ["start", "end", "ice", "snow", "film", "thaw"]:
        v[k] = (w[k] * area).sum(1) * 1000 / total
    v["generated"] = v["rock"] + v["cut"] + v["pore"] + v["excess"]
    return v


def process(path, row, ab):
    log = (path / "log").read_text().splitlines()
    w, t = raw(path, row.ofes)
    area = w["area"][0]
    total = area.sum()
    np.testing.assert_allclose(total, row.area, rtol=4 * np.finfo(np.float32).eps)
    f = w["f"][0]
    assert np.all(w["f"] == f)
    if np.any(f == 0):
        for k in [
            "intake",
            "start",
            "end",
            "ice",
            "thaw",
            "side",
            "pore",
            "deep",
            "soil_et",
        ]:
            assert abs(w[k][:, f == 0]).max() < 1e-13, (k, path)
    for k in ["surface", "lateral", "recharge", "sediment", "detachment", "deposition"]:
        assert t[k].min() >= 0, (row.hill, k, t[k].min())
    v = stats(t, w)
    rec = {
        "hbp": sha(path / "pass.hbp"),
        "water_sha": sha(path / "water"),
        "terminal_sha": sha(path / "terminal"),
    }
    if row.arm == "B":
        assert rec["hbp"] == ab.loc[row.hill, "hbp_sha256_B"], path
    for s in log:
        if s.startswith("balance="):
            key, days, drift, peak, bound = s.split()[:5]
            assert days == "days=8766"
            name = key.split("=")[1]
            rec[name + "_peak"] = abs(float(peak.split("=")[1]))
            rec[name + "_drift"] = abs(float(drift.split("=")[1]))
            assert rec[name + "_peak"] <= float(bound.split("=")[1])
        if s.startswith("cost,"):
            wall, user, system, rss = map(float, s.split(",")[1:])
            rec.update(elapsed_s=wall, cpu_s=user + system, rss_kib=rss)
    assert all(
        k + "_drift" in rec for k in ["surface", "soil", "hill", "link", "lateral"]
    )
    rec["pure_soil_m3"] = abs(w["residual"] * area).max()
    rec["handoff_mm"] = (
        max(
            abs(t[k] - w[key][:, -1] * area[-1]).max()
            for k, key in [("surface", "out"), ("lateral", "side")]
        )
        * 1000
        / total
    )
    rec["basal_m3"] = abs(t["recharge"] - (w["deep"] * area).sum(1)).max()
    rec["sed_day_kg"] = abs(t["completed"] - t["deposition"] - t["sediment"]).max()
    rec["sed_pending_kg"] = (t["detachment"] - t["deposition"] - t["sediment"]).sum()
    # The pass retains f32 surface and lateral volume fields. Compare depths
    # separately from the solver's f64 trial and link checks.
    assert np.isfinite(list(rec.values())[3:]).all()
    g = extract(log, "hour", hour)
    c = extract(log, "cell", cell)
    assert len(g) == 336 * row.ofes
    g = g.sort_values(["year", "doy", "h", "ofe"])
    ix = ["year", "doy", "h", "ofe"]
    g = g.set_index(ix)

    def m3(field):
        return g[field].values.reshape(-1, row.ofes) * area

    blocks = m3("cut")
    if len(c):
        c["error"] = (
            c.start
            + c.rain
            + c.credit
            + c.groupby(ix).percolation.shift(fill_value=0)
            - c.percolation
            - c.side
            - c.end
        )
        c["area"] = area[c.ofe.astype(int) - 1] * f[c.ofe.astype(int) - 1]
        rec["cell_m3"] = abs(c.error * c.area).max()
        assert (
            (c[["end", "rain", "credit", "side", "percolation", "ice"]] >= 0)
            .all()
            .all()
        )
        mapped = c.groupby(ix)[["credit", "side"]].sum().reindex(g.index, fill_value=0)
        rec["receipt_m3"] = abs(
            mapped.credit.values.reshape(-1, row.ofes) * area * f
            + blocks
            - m3("incoming")
        ).max()
        rec["debit_m3"] = abs(
            mapped.side.values.reshape(-1, row.ofes) * area * f - m3("side")
        ).max()
        c = c.drop(columns=["error", "area"])
    rec["lateral_m3"] = abs(m3("side")[:, :-1] - m3("incoming")[:, 1:]).max(initial=0)
    for k in [
        "rock",
        "incoming",
        "intake",
        "cut",
        "out",
        "deep",
        "side",
        "pore",
        "runon",
    ]:
        np.testing.assert_allclose(
            m3(k).reshape(14, 24, -1).sum(1),
            w[k][dates.ravel()] * area,
            atol=2e-8,
            rtol=1e-10,
        )
    annual = {
        k: x[eval_slice].sum() / 22
        for k, x in v.items()
        if k in terms + local + ["generated"]
    }
    sept = (cal.year >= 1982) & (cal.month == 9)
    annual.update(
        september=v["end"][sept].mean(),
        mean_swe=v["snow"][eval_slice].mean(),
        mean_ice=v["ice"][eval_slice].mean(),
        frozen_days=(v["ice"][eval_slice] > 0).sum(),
        mineral=f @ area / total,
        ponded=v["thaw"][eval_slice].mean(),
    )
    event = pd.DataFrame({k: v[k][weeks].sum(1) for k in terms + local + ["generated"]})
    event["event"] = autumn.date.values
    event["opening"] = v["start"][weeks[:, 0]]
    event["closing"] = v["end"][weeks[:, -1]]
    event["peak"] = v["surface"][weeks].max(1)
    event["snow_open"] = v["snow"][weeks[:, 0] - 1]
    daily = pd.DataFrame(
        {
            k: v[k][dates.ravel()]
            for k in terms
            + [
                "generated",
                "rock",
                "cut",
                "pore",
                "intake",
                "reinfil",
                "end",
                "ice",
                "snow",
            ]
        }
    )
    daily["date"] = cal[dates.ravel()].strftime("%Y-%m-%d")
    # Rows in the hour file use per-OFE depths. Cell fluxes use mineral area.
    ofe = []
    for j in range(row.ofes):
        for ev, mask in zip(targets.date, dates):
            ofe.append(
                dict(
                    ofe=j + 1,
                    event=ev,
                    f=f[j],
                    area=area[j],
                    opening=w["start"][mask[0], j] * 1000,
                    closing=w["end"][mask[-1], j] * 1000,
                    **{k: w[k][mask, j].sum() * 1000 for k in local},
                )
            )
    return rec, annual, event, daily, pd.DataFrame(ofe), g.reset_index(), c, w


def one(work, i):
    out = work / "cache" / str(i)
    out.mkdir(parents=True, exist_ok=True)
    cases = pd.read_csv(work / "results/cases.csv")
    ab = read("paired").set_index("hill")
    tested = {}
    results = {
        k: [] for k in ["checks", "means", "events", "days", "ofes", "hours", "cells"]
    }
    for row in cases[cases.hill == i].itertuples():
        a = row.arm
        path = work / a / str(i)
        use = (path / "reuse").read_text() if (path / "reuse").exists() else a
        if a == use:
            assert (path / "ok").read_text() == sha(
                path.resolve().parents[1] / "solver"
            )
            tested[a] = process(path, row, ab)
        rec, annual, event, daily, ofe, g, c, w = tested[use]
        ref = tested["B"][-1]
        key = {"hill": i, "arm": a}
        results["checks"].append(
            dict(
                **key,
                run=use,
                **rec,
                max_canopy_delta=abs(w["canopy"] - ref["canopy"]).max(),
                max_snow_delta_mm=abs(w["snow"] - ref["snow"]).max() * 1000,
                max_liquid_delta_mm=abs(w["liquid"] - ref["liquid"]).max() * 1000,
            )
        )
        results["means"].append(dict(**key, **annual))
        for name, df in [
            ("events", event),
            ("days", daily),
            ("ofes", ofe),
            ("hours", g),
            ("cells", c),
        ]:
            if name in ["hours", "cells"] and i not in TARGETS:
                continue
            results[name].append(df.assign(**key))
    for k, v in results.items():
        if v:
            frame = (
                pd.DataFrame(v)
                if isinstance(v[0], dict)
                else pd.concat(v, ignore_index=True)
            )
            frame.to_pickle(out / (k + ".pkl"))
    (out / "done").touch()
    print("reduced", i, flush=True)


if __name__ == "__main__":
    work = Path(sys.argv[1])
    for i in sys.argv[2:]:
        one(work, int(i))
