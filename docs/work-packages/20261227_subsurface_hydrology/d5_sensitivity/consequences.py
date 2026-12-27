"""Compare resolution increments and conditional responses, always coarse minus fine."""

import hashlib
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
from exports import ALT, FLUX, cases, key, sha, uniform


def get(work, case):
    x = pd.read_parquet(work / "cache" / key(*case))
    return x.loc["1982" : "2002" if case[0] == "cedar" else "2025"]


def year(x):
    return x[FLUX].groupby(x.index.year).sum()


def pairs(x, y):
    assert x.index.equals(y.index)
    days = pd.DataFrame(
        {
            "coarse": x.surface,
            "fine": y.surface,
            "coarse_peak": x.peak,
            "fine_peak": y.peak,
            "coarse_h": x.hour,
            "fine_h": y.hour,
        }
    )
    active = (x.surface > 0) | (y.surface > 0)
    g = (~active).cumsum()[active]
    windows = (
        days[active]
        .groupby(g)
        .agg({"coarse": "sum", "fine": "sum", "coarse_peak": "max", "fine_peak": "max"})
    )
    windows.index = days.index[active][~g.duplicated()]
    return {"annual": year(x - y), "days": days, "windows": windows}


def supplied(out, operator, basin, label, tables):
    for kind, table in tables.items():
        name = f"{basin}-{label}-{kind}.csv"
        path = operator / name
        expected = pd.read_csv(path, index_col=0, parse_dates=kind != "annual")
        pd.testing.assert_frame_equal(
            table, expected, check_exact=True, check_freq=False, check_index_type=False
        )
        out["reproduction"].append(
            {"file": name, "rows": len(table), "sha256": sha(path)}
        )


def stats(out, meta, x, y, sample):
    if not len(x):
        return
    assert x.index.equals(y.index)
    delta = x - y
    worst = delta.abs().idxmax()
    rel = 100 * (x[y > 0] / y[y > 0] - 1)
    row = dict(
        **meta,
        sample=sample,
        count=len(delta),
        zero_reference=int((y == 0).sum()),
        higher=int((delta > 0).sum()),
        median_abs_pct=rel.abs().median(),
        max_abs_pct=rel.abs().max(),
        over_5=int((rel.abs() > 5).sum()),
        median_signed_pct=rel.median(),
        median_abs=delta.abs().median(),
        max_date=worst,
        coarse=x[worst],
        fine=y[worst],
        delta=delta[worst],
    )
    if len(rel):
        date = rel.abs().idxmax()
        row.update(pct_date=date, pct_coarse=x[date], pct_fine=y[date])
    out["events"].append(row)


def compare(out, meta, x, y, common=None, operator=None):
    tables = pairs(x, y)
    if operator:
        supplied(out, operator, meta["basin"], meta["grid"], tables)
    for flux in FLUX:
        annual = tables["annual"][flux]
        ref = year(y)[flux]
        delta = x[flux] - y[flux]
        date = delta.abs().idxmax()
        worst = annual.abs().idxmax()
        out["partition"].append(
            dict(
                **meta,
                flux=flux,
                years=len(annual),
                higher=int((annual > 0).sum()),
                lower=int((annual < 0).sum()),
                fine_mean=ref.mean(),
                mean=annual.mean(),
                sum=annual.sum(),
                min_year_delta=annual.min(),
                max_year_delta=annual.max(),
                worst_year=worst,
                year_coarse=year(x)[flux][worst],
                year_fine=ref[worst],
                max_day=date,
                coarse=x.loc[date, flux],
                fine=y.loc[date, flux],
                day_delta=delta[date],
            )
        )
    for kind in ("days", "windows"):
        data = tables[kind]
        samples = {
            f"either-{i}": data[["coarse", "fine"]].max(axis=1) >= i
            for i in (5, 10, 20)
        }
        if kind == "days" and common is not None:
            samples["common-10"] = common
        for label, keep in samples.items():
            for field, suffix in (("surface", ""), ("peak", "_peak")):
                stats(
                    out,
                    dict(**meta, period=kind, field=field),
                    data["coarse" + suffix][keep],
                    data["fine" + suffix][keep],
                    label,
                )
    days = tables["days"]
    selected = days[["coarse", "fine"]].max(axis=1) >= 10
    for date, r in days[selected].iterrows():
        q, p = r.coarse - r.fine, r.coarse_peak - r.fine_peak
        if (
            abs(q) > 0.05 * r.fine
            or abs(p) > 0.05 * r.fine_peak
            or date == pd.Timestamp("1995-11-11")
        ):
            out["tails"].append(
                dict(
                    **meta,
                    date=date,
                    **r.to_dict(),
                    week_delta=(x.surface - y.surface)
                    .loc[date : date + pd.Timedelta(days=6)]
                    .sum(),
                )
            )


def response(out, meta, a, b, x, y):
    # Changed minus uniform on the same grid. Use the four-run union.
    wet = pd.concat([r.surface for r in (a, b, x, y)], axis=1).max(axis=1) >= 10
    for period, coarse, fine in (
        ("annual", year(a - x), year(b - y)),
        (
            "days",
            (a - x).loc[wet, ["surface", "peak"]],
            (b - y).loc[wet, ["surface", "peak"]],
        ),
    ):
        for field in coarse:
            left, right = coarse[field], fine[field]
            diff = left - right
            flips = left * right < 0
            row = dict(
                **meta,
                period=period,
                field=field,
                count=len(left),
                mean_coarse=left.mean(),
                mean_fine=right.mean(),
                mean_delta=diff.mean(),
                median_abs_fine=right.abs().median(),
                median_abs_delta=diff.abs().median(),
                reversals=int(flips.sum()),
                ties_one_grid=int(((left == 0) ^ (right == 0)).sum()),
            )
            if len(left):
                date = diff.abs().idxmax()
                row.update(
                    worst=date, coarse=left[date], fine=right[date], delta=diff[date]
                )
            if flips.any():
                date = diff[flips].abs().idxmax()
                row.update(flip=date, flip_coarse=left[date], flip_fine=right[date])
                for t in left.index[flips]:
                    context = {}
                    for side, changed, control in [("coarse", a, x), ("fine", b, y)]:
                        if period == "days":
                            context[side + "_control"] = control.loc[t, field]
                            context[side + "_changed"] = changed.loc[t, field]
                            stop = t + pd.Timedelta(days=6)
                            if stop <= control.index[-1]:
                                op = "max" if field == "peak" else "sum"
                                context[side + "_week"] = changed.loc[
                                    t:stop, field
                                ].agg(op) - control.loc[t:stop, field].agg(op)
                        else:
                            context[side + "_control"] = year(control).loc[t, field]
                            context[side + "_changed"] = year(changed).loc[t, field]
                    out["reversals"].append(
                        dict(
                            **meta,
                            period=period,
                            field=field,
                            date=t,
                            coarse=left[t],
                            fine=right[t],
                            delta=diff[t],
                            **context,
                        )
                    )
            out["responses"].append(row)


def run(work, archive, operator=None):
    out = defaultdict(list)
    if operator:
        path = archive / key("cedar", "integrated", 8, 80) / "hills/1/H1.hbp"
        raw = subprocess.check_output([work / "hours", path])
        assert hashlib.sha256(raw).hexdigest() == sha(operator / "check.csv")
        out["reproduction"].append(
            {
                "file": "check.csv",
                "rows": raw.count(b"\n") - 1,
                "sha256": sha(operator / "check.csv"),
            }
        )
    for basin in ALT:
        base = {
            (k, n): get(work, (b, label, k, n))
            for b, label, k, n in uniform()
            if b == basin
        }
        common = (
            pd.concat([base[8, n].surface for n in (40, 80, 160)], axis=1).max(axis=1)
            >= 10
        )
        for k in (8, 16, 32):
            for n, grid in ((40, "2m-1m"), (80, "1m-0.5m")):
                meta = {
                    "basin": basin,
                    "profile": "uniform",
                    "grid": grid,
                    "clock": str(k),
                }
                compare(
                    out,
                    meta,
                    base[k, n],
                    base[k, n * 2],
                    common,
                    operator if k == 8 else None,
                )
        for n, grid in ((160, "0.5m"), (80, "1m-0.5m")):
            for k in (8, 16, 32):
                meta = {
                    "basin": basin,
                    "profile": "uniform",
                    "grid": grid,
                    "clock": f"{k}-60",
                }
                compare(out, meta, base[k, n], base[60, 160], common)
        for b, label, k, n in cases():
            if b != basin or n != 80:
                continue
            a, y = [get(work, (b, label, k, count)) for count in (80, 160)]
            meta = {"basin": b, "profile": label, "grid": "1m-0.5m", "clock": str(k)}
            compare(out, meta, a, y, common)
            response(out, meta, a, y, base[k, 80], base[k, 160])
    for name, rows in out.items():
        pd.DataFrame(rows).to_csv(
            work / f"{name}.csv", index=False, float_format="%.12g"
        )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
