"""Compare simulated fluxes by exact OFE and calendar date, including dry days."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from replay_timing import CASES, DATES, MODES

# Shared readers use the paths registered in replay_timing.
# isort: split
from analyze import save
from extract import event_dates, key
from probe import FIELDS

dates = pd.DatetimeIndex(DATES)
codes = np.asarray(dates.year * 1000 + dates.dayofyear)
size = len(codes)
columns = [
    *FIELDS,
    "opening",
    "pool",
    "reserved",
    "released",
    "demand",
    "net",
    "scheduled",
]
scalar = {"q": 1000, "peak": 3.6e6, "sed": 1}
dtype = np.dtype([("daily", "<f8", len(columns)), ("hours", "<f4", 24)])
work = Path(sys.argv[1])
census = Path(sys.argv[2])


def read(path):
    raw = np.fromfile(path / "daily.bin", dtype=dtype)
    assert len(raw) == size and np.isfinite(raw["daily"]).all()
    d = dict(zip(columns, raw["daily"].T))
    assert np.array_equal(codes, d["year"] * 1000 + d["day"])
    ev = np.loadtxt(path / "events.csv", delimiter=",")
    assert np.isfinite(ev).all()
    k = np.searchsorted(codes, key(ev))
    assert np.array_equal(codes[k], key(ev))
    assert np.array_equal(d["q"][k], ev[:, 4])
    d["peak"] = np.zeros(size)
    d["sed"] = np.zeros(size)
    d["irs"] = np.zeros(size, dtype=bool)
    d["irs"][k] = ev[:, 3] == 1
    d["peak"][k] = ev[:, 5]
    d["sed"][k] = ev[:, 8]
    d["hours"] = raw["hours"]
    assert (raw["hours"] >= 0).all()
    assert np.array_equal(np.cumsum(raw["hours"], axis=1)[:, -1], d["ret"])
    assert np.array_equal(d["opening"][1:], d["pool"][:-1]) and d["opening"][0] == 0
    assert np.array_equal(d["start"][1:], d["end"][:-1])
    assert (d["pool"] <= d["request"]).all() and (d["pool"] >= 0).all()
    return d


def maxgap(rec, name, x, y, scale):
    i = np.abs(y - x).argmax()
    rec[name + "_date"] = codes[i]
    rec[name + "_ref"] = x[i] * scale
    rec[name + "_trial"] = y[i] * scale
    rec[name + "_abs"] = abs(y[i] - x[i]) * scale


def parity(meta, d, src):
    a = np.fromfile(src / "hour.bin", dtype="<f4").reshape(size, 37)
    assert np.array_equal(a[:, 0] * 1000 + a[:, 1], codes) and (a[:, 2] == 1).all()
    assert np.isfinite(a).all() and (a[:, 13:] >= 0).all()
    obs = np.loadtxt(src / "census.csv", delimiter=",")
    assert np.array_equal(key(obs), codes[d["irs"]])
    assert np.array_equal(np.cumsum(a[:, 13:], axis=1)[d["irs"], -1], obs[:, 5])
    r = dict(
        meta,
        forest_q_mm=obs[:, 3].sum() * 1000,
        forest_peak_mm_h=obs[:, 4].max() * 3.6e6,
    )
    for name, col, scale in [("q", 3, 1000), ("peak", 4, 3.6e6)]:
        x = d[name].copy()
        x[d["irs"]] = obs[:, col]
        maxgap(r, name, x, d[name], scale)
    maxgap(r, "release", a[:, 12].astype(float), d["released"], 1000)
    i, h = np.unravel_index(np.abs(a[:, 13:] - d["hours"]).argmax(), (size, 24))
    r.update(
        hour_date=codes[i],
        hour=h + 1,
        hour_abs=abs(float(a[i, 13 + h]) - d["hours"][i, h]) * 1000,
    )
    e = np.loadtxt(src / "element.dat", skiprows=2, usecols=[1, 2, 3, 23])
    r["forest_element_kg_m"] = e[:, 3].sum()
    native = np.zeros(size)
    native[np.searchsorted(codes, event_dates(e))] = e[:, 3]
    maxgap(r, "delivery", native, d["sed"], 1)
    return r


def history(meta, mode, d, b):
    residual = (
        d["start"]
        + d["rain"]
        - d["end"]
        - d["q"]
        - d["deep"]
        - d["lateral"]
        - d["ep"]
        - d["es"]
    ) * 1000
    allocated = d["scheduled"]
    if mode == "legacy":
        allocated = (d["after"] - d["before"] + d["demand"].clip(max=0)).clip(min=0)
    if mode == "input":
        allocated = d["fin"] - d["net"]
    error = d["opening"] + d["residue"] - d["reserved"] - d["pool"] - allocated
    assert (d["reserved"] >= 0).all() and (d["released"] >= 0).all()
    r = dict(
        meta,
        mode=mode,
        negative_days=(d["demand"] < 0).sum(),
        negative_wet_days=((d["demand"] < 0) & (d["residue"] > 0)).sum(),
        min_demand_mm=d["demand"].min() * 1000,
        min_date=codes[d["demand"].argmin()],
        closure_mm=residual.sum(),
        max_abs_closure_mm=np.abs(residual).max(),
        closure_date=codes[np.abs(residual).argmax()],
        pool_error_mm=np.abs(error).max() * 1000,
        max_pool_mm=d["pool"].max() * 1000,
        overnight_days=(d["pool"] > 0).sum(),
        peak_mm_h=d["peak"].max() * 3.6e6,
        delivery_kg_m=d["sed"].sum(),
        end_mm=d["end"][-1] * 1000,
        final_pool_mm=d["pool"][-1] * 1000,
    )
    for name in [
        "rain",
        "residue",
        "reserved",
        "released",
        "q",
        "ret",
        "storm",
        "ep",
        "es",
        "lateral",
        "deep",
    ]:
        r[name + "_mm"] = d[name].sum() * 1000
    for name, scale in scalar.items():
        maxgap(r, name, b[name], d[name], scale)
    wet = d["ret"] > 0
    r["return_days"] = wet.sum()
    r["last_high"] = (d["last"] > d["early"]).sum()
    r["last_mm"] = d["last"].sum() * 1000
    r["first_high"] = (d["hours"][:, 0] > d["hours"][:, 1:].max(axis=1)).sum()
    r["return_only"] = (wet & (d["storm"] == 0)).sum()
    r["ret_above_zero_new"] = (wet & (b["ret"] == 0)).sum()
    r["ret_lost"] = (~wet & (b["ret"] > 0)).sum()
    r["wet_gained"] = ((d["q"] > 0) & (b["q"] == 0)).sum()
    r["wet_lost"] = ((d["q"] == 0) & (b["q"] > 0)).sum()
    return r


def compare(hill):
    meta = {"scenario": hill.parent.name, "hill": int(hill.name[1:]), "ofe": 1}
    histories, checks, changes, controls = [], [], [], []
    for mode in MODES:
        series = {case: read(work / mode / hill / case) for case in CASES}
        if mode == "legacy":
            legacy = series
        for case, d in series.items():
            b = legacy[case]
            tag = dict(meta, case=case)
            histories.append(history(tag, mode, d, b))
            if mode == "uniform":
                checks.append(parity(tag, d, work / "forest" / hill / case))
            if case == "baseline":
                mask = (b["peak"] >= 1e-7) & b["irs"]
                for label, keep in [
                    ("all", mask),
                    ("release_and_return", mask & (b["released"] > 0) & (b["ret"] > 0)),
                    ("no_release", mask & (b["released"] == 0)),
                    (
                        "return_only_with_release",
                        mask & (b["released"] > 0) & (b["storm"] == 0) & (b["ret"] > 0),
                    ),
                ]:
                    controls.append(
                        pd.DataFrame(
                            dict(
                                **tag,
                                mode=mode,
                                subset=label,
                                date=codes[keep],
                                peak=b["peak"][keep] * 3.6e6,
                                trial=d["peak"][keep] * 3.6e6,
                                delta_q=(d["q"][keep] - b["q"][keep]) * 1000,
                                delta_sed=d["sed"][keep] - b["sed"][keep],
                            )
                        )
                    )
                continue
            sign = 1 if case == "cover-plus" else -1
            for name, floor in [("peak", 1e-7), ("q", 1e-5)]:
                x0 = legacy["baseline"][name]
                y0 = b[name]
                x = series["baseline"][name]
                y = d[name]
                mask = (x0 >= floor) & (y0 > 0) & legacy["baseline"]["irs"] & b["irs"]
                current = (x >= floor) & (y > 0) & series["baseline"]["irs"] & d["irs"]
                keep = mask | current
                changes.append(
                    pd.DataFrame(
                        dict(
                            **tag,
                            mode=mode,
                            metric=name,
                            date=codes[keep],
                            original=mask[keep],
                            eligible=current[keep],
                            before=(y0[keep] - x0[keep]) * sign * scalar[name],
                            change=(y[keep] - x[keep]) * sign * scalar[name],
                            twofold=(y[keep] > 2 * x[keep]) | (2 * y[keep] < x[keep]),
                        )
                    )
                )
    return histories, checks, pd.concat(changes), pd.concat(controls)


def aggregate(frame):
    rows = []
    for (sc, mode), g in frame[frame.case == "baseline"].groupby(["scenario", "mode"]):
        totals = g.sum(numeric_only=True)
        r = {
            "scenario": sc,
            "mode": mode,
            "hills": len(g),
            "last_high_pct": 100 * totals.last_high / totals.return_days,
            "first_high_pct": 100 * totals.first_high / totals.return_days,
            "last_volume_pct": 100 * totals.last_mm / totals.ret_mm,
        }
        for name in [
            "q",
            "storm",
            "ret",
            "ep",
            "es",
            "lateral",
            "deep",
            "released",
            "residue",
            "end",
        ]:
            r[name + "_mm"] = g[name + "_mm"].mean()
        r["sed_kg_m"] = g.delivery_kg_m.mean()
        for name in [
            "return_days",
            "wet_gained",
            "wet_lost",
            "ret_above_zero_new",
            "ret_lost",
            "overnight_days",
        ]:
            r[name] = totals[name]
        rows.append(r)
    return rows


def summarize(changes, controls):
    rows = []
    for keys, g in changes.groupby(["scenario", "mode", "metric"]):
        sc, mode, name = keys
        r = g[g.eligible]
        a = g[g.original & g.eligible]
        rev = a[a.before > 0]
        rows.append(
            {
                "scenario": sc,
                "mode": mode,
                "metric": name,
                "eligible": len(r),
                "lost": (g.original & ~g.eligible).sum(),
                "gained": (~g.original & g.eligible).sum(),
                "strict": (r.change > 0).sum(),
                "ties": (r.change == 0).sum(),
                "twofold": r.twofold.sum(),
                "matched": len(a),
                "original_reversals_matched": len(rev),
                "still_same": (rev.change > 0).sum(),
                "now_tied": (rev.change == 0).sum(),
                "now_inverse": (rev.change < 0).sum(),
                "median_abs_before": rev.before.median(),
                "median_abs_after": rev.change.abs().median(),
                "abs_change_reduction_pct": 100
                * (1 - rev.change.abs().sum() / rev.before.sum()),
            }
        )
    save(work, "cover", rows)
    rows = []
    for (sc, mode, label), g in controls.groupby(["scenario", "mode", "subset"]):
        diff = g.trial - g.peak
        loc = diff.abs().idxmax()
        rows.append(
            {
                "scenario": sc,
                "mode": mode,
                "subset": label,
                "n": len(g),
                "lower": (diff < 0).sum(),
                "higher": (diff > 0).sum(),
                "unchanged": (diff == 0).sum(),
                "absent": g.trial.eq(0).sum(),
                "median_change_mm_h": diff.median(),
                "median_change_pct": (diff / g.peak * 100).median(),
                "p05_pct": (diff / g.peak * 100).quantile(0.05),
                "p95_pct": (diff / g.peak * 100).quantile(0.95),
                "max_abs_mm_h": diff.abs().max(),
                "hill": g.hill[loc],
                "date": g.date[loc],
                "legacy_mm_h": g.peak[loc],
                "trial_mm_h": g.trial[loc],
                "median_abs_runoff_change_mm": g.delta_q.abs().median(),
                "median_abs_delivery_change_kg_m": g.delta_sed.abs().median(),
            }
        )
    save(work, "peaks", rows)


if __name__ == "__main__":
    hills = sorted(
        p.parent.relative_to(work / "legacy")
        for p in (work / "legacy").glob("*/*/cover-plus")
    )
    assert len(hills) == 264
    with ProcessPoolExecutor(int(sys.argv[3])) as pool:
        blocks = list(pool.map(compare, hills))
    histories, checks, changes, controls = zip(*blocks)
    frame = pd.DataFrame([r for h in histories for r in h])
    save(work, "histories", frame)
    save(work, "parity", [r for h in checks for r in h])
    save(work, "balances", aggregate(frame))
    summarize(
        pd.concat(changes, ignore_index=True), pd.concat(controls, ignore_index=True)
    )
