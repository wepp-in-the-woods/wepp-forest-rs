"""Check each surface-only call, then compare Cedar exports to the unmodified history."""

import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d5_sensitivity"))
from annual import annual, checked
from exports import FLUX, MANIFEST, hashes, ledgers, paths, read, series
from impact_runs import BINARY, sha
from inspect_planes import audit
from sync_reduce import geometry
from trials import CASES, LATENT, SECONDS, path
from winter_check import trace

DAYS = paths("cedar")
EVAL = slice("1982", "2002")


def thermal(root):
    calls = []
    # OPEN and CLOSE bracket each column in the February–March 1997 trace.
    watch = None
    with (root / "1.log").open() as stream:
        for line in stream:
            if line.startswith("OPEN,"):
                watch = tuple(map(int, line.split(",")[1:3]))
            elif line.startswith("CLOSE,"):
                watch = None
            if not line.startswith("MELT,"):
                continue
            day, temp, snow, ks, residue, kr, dz, i0, i1, l0, l1, p0, p1 = map(
                float, line.split(",")[1:]
            )
            # The meteorological interface sends residue depth as f32.
            residue = float(np.float32(residue))
            resistance = dz / (2 * 1.75)
            if snow > 0.001 and ks > 1e-12:
                resistance += snow / ks
            if residue > 0.001 and kr > 1e-12:
                resistance += residue / kr
            available = SECONDS * temp / resistance
            expected = min(i0 * LATENT, available)
            used = (i0 - i1) * LATENT
            balance = dz * (l1 - l0) + (p1 - p0) + (i1 - i0)
            # Two cover terms, heat conversion, and the fine-cell phase and volume updates.
            tol = 32 * np.finfo(float).eps
            assert temp >= 0.01 and i0 >= 1e-5 and 0 <= i1 < i0 and p1 >= p0
            assert abs(expected - used) <= tol * i0 * LATENT, (line, expected, used)
            assert abs(balance) <= tol * (i0 + p0 + dz * l0)
            if not calls:
                assert watch is not None and day == watch[0]
                first = {
                    "date": pd.Timestamp(1997, 1, 1) + pd.Timedelta(days=day - 1),
                    "column": watch[1],
                    "temp_c": temp,
                    "resistance_m2_k_w": resistance,
                }
            calls.append(
                {
                    **(first if not calls else {}),
                    "day": int(day),
                    "opening_m": i0,
                    "closing_m": i1,
                    "pond_gain_m": p1 - p0,
                    "heat_j_m2": available,
                    "used_j_m2": used,
                    "heat_error_j_m2": used - expected,
                    "water_error_m": balance,
                }
            )
    return calls


def first_rows(parent, root):
    fields = ["frozwt", "RM", "Snow-Water", "SoilWaterTotal"]
    left, right = [
        read(r / "hills/1/interchange/H.wat.parquet", fields, DAYS)
        for r in (parent, root)
    ]
    for field in fields:
        changed = np.flatnonzero(left[field] != right[field])
        if changed.size:
            i, j = np.unravel_index(changed[0], left[field].shape)
            yield {
                "field": field,
                "date": DAYS[i],
                "column": j + 1,
                "parent": left[field][i, j],
                "trial": right[field][i, j],
            }


def compare(out, x, y):
    # x is the surface-only calculation, y is the original archived run.
    delta = x - y
    for field in [*FLUX, "peak", "swe", "ice", "stock", "liquid"]:
        d = delta[field]
        annual_delta = d.loc[EVAL].groupby(d.loc[EVAL].index.year).sum()
        worst = d.abs().idxmax()
        first = d[d != 0].first_valid_index()
        result = {
            "field": field,
            "first": first,
            "parent_first": y.loc[first, field] if first else None,
            "trial_first": x.loc[first, field] if first else None,
            "worst": worst if d[worst] != 0 else None,
            "parent": y.loc[worst, field],
            "trial": x.loc[worst, field],
            "delta": d[worst],
            "changed_days": (d != 0).sum(),
        }
        if field in FLUX:
            year = annual_delta.abs().idxmax()
            result.update(
                full=d.sum(),
                evaluation=annual_delta.sum(),
                annual_mean=annual_delta.mean(),
                annual_mae=annual_delta.abs().mean(),
                year=year,
                year_delta=annual_delta[year],
                in_1997=annual_delta[1997],
            )
        out["effects"].append(result)
    summer = delta.loc[EVAL]
    summer = annual(summer[summer.index.month.isin([7, 8, 9])])
    for year, r in annual(delta.loc[EVAL]).iterrows():
        out["corrected_years"].append(
            dict(
                year=year,
                **r.to_dict(),
                **summer.loc[year].add_prefix("jas_").to_dict(),
            )
        )
    for date in [
        "1994-10-26",
        "1994-10-27",
        "1997-02-04",
        "1997-02-08",
        "1997-02-10",
        "1997-02-28",
        "1997-03-01",
        "1997-03-02",
        "1997-03-07",
        "1997-03-08",
        "1997-03-09",
        "1997-04-05",
        "1999-01-16",
        "1999-01-17",
        "1999-02-22",
        "1999-02-23",
        "1999-02-24",
        "1999-02-25",
        "1999-02-28",
        "1999-11-25",
    ]:
        for label, data in [("parent", y), ("trial", x)]:
            out["event"].append(
                dict(
                    arm=label,
                    date=date,
                    **data.loc[
                        date,
                        [
                            "stock",
                            "ice",
                            "swe",
                            "liquid",
                            "surface",
                            "peak",
                            "hour",
                            "delivery",
                        ],
                    ].to_dict(),
                    week=data.surface.loc[
                        date : pd.Timestamp(date) + pd.Timedelta(days=6)
                    ].sum(),
                )
            )


def collect(args):
    work, archive, case = args
    t, k, n = case
    name = path(case)
    parent, root = archive / name, work / name
    out = defaultdict(list)
    row = hashes(root)
    assert (
        row["deck"] == MANIFEST.loc[name, "deck"]
        and row["spec"] == MANIFEST.loc[name, "spec"]
    )
    assert geometry(parent) == geometry(root)
    row.update(ledgers(root, DAYS, k))
    row.update(audit(root, n, k, t, "D"))
    assert row["column_hours"] == 4 * 24 * n and row["strips"] == 80 / t
    calls = thermal(root)
    row.update(
        binary=sha(work / BINARY),
        calls=len(calls),
        partial=sum(r["closing_m"] > 0 for r in calls),
        small_residual=sum(0 < r["closing_m"] < 1e-5 for r in calls),
        max_heat_error_j_m2=max((abs(r["heat_error_j_m2"]) for r in calls), default=0),
        max_water_error_m=max((abs(r["water_error_m"]) for r in calls), default=0),
    )
    assert calls
    out["first_call"].append(calls[0])
    out["manifest"].append(row)
    out["first"].extend(first_rows(parent, root))
    daily, _, _ = trace(root)
    assert len(daily) == 35 * n and (daily.natural == daily.used).all()
    for day, r in daily.groupby("day"):
        out["winter"].append(
            {
                "day": day,
                "activated": r.used.sum(),
                "frontless_ice": ((r.front_m == 0) & (r.surface_ice_m >= 1e-5)).sum(),
                "ice_columns": r.frozen.sum(),
                "swe_columns": (r.swe_m > 0).sum(),
                "snowfall_mm": r.snowfall_m.mean() * 1000,
            }
        )
    if n == 40:
        out["column"].extend(daily[daily.col == 25].to_dict("records"))
    x = series(root / "hills/1", work / "hours", "cedar", n)
    y = checked(parent, work / "hours", "cedar", n, MANIFEST.loc[name])
    compare(out, x, y)
    return case, out, x, y


def main(work, archive):
    tables = defaultdict(list)
    results = {}
    with ProcessPoolExecutor(4) as pool:
        for case, out, x, y in pool.map(collect, ((work, archive, c) for c in CASES)):
            results[case] = {"parent": y, "trial": x}
            for field, rows in out.items():
                tables[field].extend(dict(path=path(case), **row) for row in rows)
    for pair, (a, b) in zip(["8 minus 16", "1 m minus 0.5 m"], [CASES[:2], CASES[2:]]):
        for arm in ("parent", "trial"):
            x, y = results[a][arm].loc[EVAL], results[b][arm].loc[EVAL]
            mask = (x.surface >= 10) | (y.surface >= 10)
            yearly = annual(x - y)
            for field in FLUX:
                d = yearly[field]
                i = d.abs().idxmax()
                tables["annual_pairs"].append(
                    {
                        "pair": pair,
                        "arm": arm,
                        "field": field,
                        "signed_mean": d.mean(),
                        "mean_abs": d.abs().mean(),
                        "p95_abs": d.abs().quantile(0.95),
                        "worst_year": i,
                        "year_delta": d[i],
                        "higher": (d > 0).sum(),
                    }
                )
            for field in ("surface", "peak"):
                diff = x[field] - y[field]
                date = diff.abs().idxmax()
                assert (y.loc[mask, field] > 0).all()
                pct = 100 * (x.loc[mask, field] / y.loc[mask, field] - 1).abs()
                extreme = pct.idxmax()
                tables["pairs"].append(
                    {
                        "pair": pair,
                        "arm": arm,
                        "field": field,
                        "days": len(pct),
                        "median": pct.median(),
                        "max_pct": pct.max(),
                        "max_pct_date": extreme,
                        "max_pct_coarse": x.loc[extreme, field],
                        "max_pct_fine": y.loc[extreme, field],
                        "n_gt5": (pct > 5).sum(),
                        "worst_date": date,
                        "coarse": x.loc[date, field],
                        "fine": y.loc[date, field],
                        "delta": diff[date],
                        "march2": diff["1997-03-02"],
                    }
                )
    for name, rows in tables.items():
        pd.DataFrame(rows).to_csv(
            work / f"{name}.csv", index=False, float_format="%.12g"
        )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
