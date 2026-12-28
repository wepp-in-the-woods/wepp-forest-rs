"""Validate each distributed extraction against its own full history."""

import io
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from recheck import view
from runs import LIVE, PILOT, PROFILES, REPEAT, U4, digest, location

# isort: split
from verify_live import (
    ARCH,
    DATES,
    FLUX,
    GROUP,
    METRICS,
    PANEL,
    checksame,
    compare_days,
    fingerprint,
    hourly,
    load,
    path,
)


def identity(home):
    return fingerprint(home, (p for p in (home / "hills").rglob("*") if p.is_file()))


def consumer(folder, key, stats, daily, rates, res):
    logs = {"WAVE": [], "BIN": []}
    with (folder / "err").open() as f:
        for line in f:
            head, _, rest = line.partition(",")
            if head in logs:
                logs[head].append(rest)

    def table(name, cols):
        return pd.read_csv(
            io.StringIO("".join(logs[name])),
            names=cols.split(),
            converters={k: float for k in cols.split()[4:]} if name == "BIN" else None,
        )

    w = table("WAVE", "year day cell steps kept incoming emitted rows minutes")
    a = table("BIN", "year day cell hour area local direct returned total")
    count = 1 if key["hill"] == 581 else 21
    n = stats["columns"]
    names = ["year", "day", "cell"]
    assert len(w) == count * n and (w.minutes == 1440).all()
    assert w[names].equals(a.iloc[::24][names].reset_index(drop=True))
    assert not w.duplicated(names).any() and w.groupby(names[:2]).size().eq(n).all()
    assert np.array_equal(
        a.hour.to_numpy().reshape(-1, 24), np.tile(np.arange(1, 25), (len(w), 1))
    )
    # Direct depth plus return depth enters the accepted consumer history.
    # The recorded return has undergone one extra area multiplication.
    np.testing.assert_allclose(
        a.direct * a.area + a.returned,
        a.total * a.area,
        rtol=3 * np.finfo(float).eps,
        atol=0,
    )
    assert (a[["direct", "returned", "total"]] >= 0).all().all()
    t = a[a.cell == n].copy()
    t["date"] = pd.to_datetime((t.year * 1000 + t.day).astype(str), format="%Y%j")
    bins = t.pivot(index="date", columns="hour", values="total")
    depth = daily.loc[bins.index, "surface"]
    norm = bins.div(bins.sum(axis=1).replace(0, 1), axis=0).mul(depth, axis=0)
    observed = rates.loc[bins.index]
    residual = (norm - observed).abs().max(axis=1)
    assert (residual <= (2 * 24 + 12) * np.finfo(float).eps * depth).all(), (
        key,
        residual,
    )
    t["direct_mm"] = t.direct * t.area * 1000 / stats["area"]
    t["return_mm"] = t.returned * 1000 / stats["area"]
    t["accepted_mm"] = t.total * t.area * 1000 / stats["area"]
    t["hbp_mm"] = observed.to_numpy().ravel()
    peak = (t.accepted_mm - t.hbp_mm).abs().idxmax()
    res["consumers"].append(
        {
            **key,
            "days": count,
            **w.iloc[:, 3:].sum().to_dict(),
            "max_normalization_mm": (t.hbp_mm - t.accepted_mm)[peak],
            "date": t.date[peak].date(),
            "hour": t.hour[peak],
            "max_residual_mm": residual.max(),
        }
    )
    if key["hill"] in [1, 101] and key["run"] != "repeat":
        for r in t[t.date.isin(pd.to_datetime(DATES[key["basin"]]))].itertuples():
            res["toe"].append(
                {
                    **key,
                    "date": r.date.date(),
                    "hour": r.hour,
                    **{
                        k: getattr(r, k)
                        for k in ["direct_mm", "return_mm", "accepted_mm", "hbp_mm"]
                    },
                }
            )
    return a


def data(root, box, source, b, h, tag, run, res):
    standard = run == "standard"
    label = {
        "stock": "stock",
        "prior": "prior",
        "standard": "standard",
        "original": "original",
        "fixed": "fixed",
        "again": "original",
        "integrated": "original",
        "repeat": "original",
    }[run]
    meta = {"basin": b, "hill": h, "path": tag, "run": run}
    assert (source / "exit").read_text().strip() == "0"
    directory = (
        root / "views" / box / b / str(h) / ("S" if standard else "D") / "replay"
    )
    view(directory, source)
    if h == 1:
        PANEL.at[(b, h), "area_m2"] = 12800
    stats = load(directory, "1980-12-31" if h == 581 else None)
    daily = pd.read_parquet(directory / "daily.parquet")
    rates = (
        hourly(directory, h, stats["area"])
        .reindex(index=daily.index, columns=range(1, 25))
        .fillna(0.0)
    )
    np.testing.assert_allclose(
        rates.sum(axis=1),
        daily.surface,
        rtol=5 * np.finfo("f").eps,
        atol=24e-6 / stats["area"],
    )
    if standard:
        daily["peak"] = rates.max(axis=1)
        daily["hour"] = rates.idxmax(axis=1).where(daily.peak > 0, 0)
    else:
        assert np.array_equal(
            daily.hour, rates.idxmax(axis=1).where(rates.max(axis=1) > 0, 0)
        )
    if tag == "D6" and run == "prior" and h not in (1, 581):
        # d6_coupled/run.py used one recorded build, no per-run marker.
        binary = digest(ARCH / "candidate/model/target/release/wepp-forest-rs")
        assert binary in (U4.parent / "d6_coupled/README.md").read_text()
    else:
        binary = (source / "binary").read_text().strip()
    if tag == "D6" and run in ("original", "fixed"):
        assert digest(LIVE / "model/target/release/wepp-forest-rs") == binary
    if tag == "shipped":
        exe = (
            root / "reference"
            if standard or run == "stock"
            else root / "model/target/release/wepp-forest-rs"
        )
        assert digest(exe) == binary
    if run in ["again", "integrated"]:
        assert digest(LIVE / "clean/model/target/release/wepp-forest-rs") == binary
    if tag == "D6" and run == "prior":
        exe = GROUP if h in (1, 581) else ARCH / "candidate"
        assert digest(exe / "model/target/release/wepp-forest-rs") == binary
    rows = None
    if tag == "shipped" and label in ("original", "fixed"):
        assert (source / "fixed-window").exists() == (label == "fixed")
        rows = consumer(directory, meta, stats, daily, rates, res)
    summary = {
        **meta,
        "days": len(daily),
        "area_m2": stats["area"],
        "cells": stats["columns"],
        "cpu_s": stats["cpu_s"],
        "rss_kib": stats["rss_kib"],
    }
    for ledger in ["hill", "surface", "soil", "lateral", "link"]:
        for k in ["worst", "drift"]:
            name = ledger + "_" + k
            if name in stats:
                summary[name + "_m3"] = stats[name]
    res["resources"].append(summary)
    res["sources"].append(
        {
            **meta,
            "binary": binary,
            "deck": fingerprint(directory / "runs", (directory / "runs").glob("*")),
            "output": identity(directory),
            **{k: stats[k] for k in ("wat", "pass", "hbp")},
        }
    )
    if h != 581 and run not in ("prior", "stock", "again", "repeat"):
        for dt in DATES[b]:
            res["events"].append(
                {
                    **meta,
                    "date": dt,
                    "opening_stock": daily.at[
                        pd.Timestamp(dt) - pd.Timedelta(days=1), "stock"
                    ],
                    **daily.loc[dt, METRICS + ["hour"]].to_dict(),
                }
            )
        eval_days = daily.loc["1982" : "2002" if b == "cedar" else "2025"]
        res["years"].append(
            {
                **meta,
                **{
                    k: eval_days[k].sum() / eval_days.index.year.nunique() for k in FLUX
                },
                "max_peak": eval_days.peak.max(),
                "date": eval_days.peak.idxmax().date()
                if eval_days.peak.max()
                else None,
                "full_surface": daily.surface.sum(),
                "full_delivery": daily.delivery.sum(),
            }
        )
    if h == 581:
        i = daily.peak.idxmax()
        res["pilot"].append(
            {
                **meta,
                **{k: daily[k].sum() for k in FLUX},
                "peak": daily.at[i, "peak"],
                "peak_date": i.date(),
                "hour": daily.at[i, "hour"],
                "stock": daily.stock.iloc[-1],
                "swe": daily.swe.iloc[-1],
            }
        )
    return daily, rates, rows


def case(job):
    root, b, h = job
    out = {
        key: []
        for key in [
            "sources",
            "resources",
            "years",
            "events",
            "consumers",
            "changes",
            "dates",
            "toe",
            "pilot",
            "parity",
            "forcing",
            "shifts",
            "wet_days",
        ]
    }
    small = (b, h) == PILOT

    def source(k):
        return location(root, k, b, h)

    for tag in ["shipped", "D6"]:
        if tag == "shipped":
            runs = {"stock": source("stock"), "original": source("original")}
            if not small:
                runs.update(fixed=source("fixed"), standard=source("standard"))
            if (b, h) == REPEAT:
                runs["repeat"] = source("repeat")
        elif small:
            runs = {"prior": source("prior"), "integrated": source("integrated")}
        else:
            ref = (
                path(GROUP, "localplane", b, h, "D")
                if h == 1
                else path(ARCH, "flux", b, h, "D")
            )
            runs = {
                "prior": ref,
                **{
                    k: path(LIVE / k, "localpanel", b, h, "D")
                    for k in ["original", "fixed"]
                },
            }
            if (b, h) in [REPEAT, ("cedar", 381)]:
                runs["again"] = source("again")
        times = {
            name: data(root, tag + "-" + name, src, b, h, tag, name, out)
            for name, src in runs.items()
        }
        before = next(iter(runs))
        for name in runs:
            if name in [before, "standard", "fixed"]:
                continue
            n = checksame(runs[name], runs[before])
            assert n == 11
            df, values, bins = times[name]
            pd.testing.assert_frame_equal(df, times[before][0], check_exact=True)
            pd.testing.assert_frame_equal(values, times[before][1], check_exact=True)
            if name == "again":
                # Same U4 timing, after formatting and a clean rebuild.
                from verify_live import history

                original = history(runs["original"], {})
                rebuilt = history(runs[name], {})
                assert original[1:] == rebuilt[1:]
                pd.testing.assert_frame_equal(original[0], rebuilt[0], check_exact=True)
            if name == "repeat":
                pd.testing.assert_frame_equal(
                    bins, times["original"][2], check_exact=True
                )
            out["parity"].append(
                {
                    "basin": b,
                    "hill": h,
                    "path": tag,
                    "run": name,
                    "files": n,
                    "days": len(df),
                    "hours": values.size,
                }
            )
        if small:
            continue
        control, base, a = times["original"]
        test, rates, x = times["fixed"]
        compare_days(
            {"case": tag, "basin": b, "hill": h}, control, test, base, rates, out
        )
        shared = (control.peak > 0) & (test.peak > 0)
        diff = out["dates"][-1]
        diff.update(
            shared=int(shared.sum()),
            gained=int(((control.peak == 0) & (test.peak > 0)).sum()),
            lost=int(((control.peak > 0) & (test.peak == 0)).sum()),
        )
        for dt in control.index[(control.peak > 0) != (test.peak > 0)]:
            out["wet_days"].append(
                {
                    "path": tag,
                    "basin": b,
                    "hill": h,
                    "date": dt.date(),
                    "original_mm": control.surface[dt],
                    "fixed_mm": test.surface[dt],
                    "original_peak_mm_h": control.peak[dt],
                    "fixed_peak_mm_h": test.peak[dt],
                    "original_lateral_mm": control.lateral[dt],
                    "fixed_lateral_mm": test.lateral[dt],
                }
            )
        for dt in control.index[shared & (control.hour != test.hour)]:
            for arm, series, d in [("original", base, control), ("fixed", rates, test)]:
                orig = int(control.hour[dt])
                new = int(test.hour[dt])
                out["shifts"].append(
                    {
                        "path": tag,
                        "basin": b,
                        "hill": h,
                        "date": dt.date(),
                        "run": arm,
                        "old_hour": orig,
                        "new_hour": new,
                        "old_bin_mm": series.at[dt, orig],
                        "new_bin_mm": series.at[dt, new],
                        "daily_mm": d.surface[dt],
                        "lateral_mm": d.lateral[dt],
                    }
                )
        if tag == "shipped":
            assert a[["year", "day", "cell", "hour"]].equals(
                x[["year", "day", "cell", "hour"]]
            )
            for term in ("local", "direct", "returned", "total"):
                delta = x[term] - a[term]
                if term == "returned":
                    delta = delta / a.area
                i = delta.abs().idxmax()
                out["forcing"].append(
                    {
                        "basin": b,
                        "hill": h,
                        "term": term,
                        "n": len(a),
                        "changed": int((delta != 0).sum()),
                        "max_signed_mm": delta[i] * 1000,
                        "year": a.year[i],
                        "day": a.day[i],
                        "cell": a.cell[i],
                        "hour": a.hour[i],
                    }
                )
    assert len({r["deck"] for r in out["sources"] if r["run"] != "standard"}) == 1
    print("checked", b, h, flush=True)
    return out


def verify(root, profiles=PROFILES + [PILOT]):
    with ProcessPoolExecutor(4) as pool:
        details = list(pool.map(case, [(root, *p) for p in profiles]))
    tables = root / "tables"
    tables.mkdir(exist_ok=True)
    for name in details[0]:
        frame = pd.DataFrame([row for d in details for row in d[name]])
        if not frame.empty:
            frame.to_csv(
                tables / (name + ".csv"),
                index=False,
                float_format="%.17g" if name in ("dates", "shifts", "toe") else "%.12g",
            )


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
