"""Reconcile the two clocks, the accepted daily histories and the grouped controls."""

import io
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from make import ARCH, HERE, digest
from results import ARCHIVE, PANEL, load, save
from run import FIELDS

ROOT = Path("/workdir/scratch/forest-d6.jbgPoGgb")
TERMS = ["et", "surface", "lateral", "basal", "base", "delivery"]


def trial(root, g, b, h, m):
    return root / g / b / str(h) / m / "candidate"


def checksame(p, q, check_area=False):
    files = [f.relative_to(p) for f in (p / "hills").rglob("*") if f.is_file()]
    assert files and set(files) == {
        f.relative_to(q) for f in (q / "hills").rglob("*") if f.is_file()
    }
    bad = [str(f) for f in files if digest(p / f) != digest(q / f)]
    if bad and check_area:
        assert {Path(v).name for v in bad} == {
            "H.wat.parquet",
            "H.wat.annual.parquet",
            "H.reporting.json",
        }
        for file in bad:
            if not file.endswith(".parquet"):
                continue
            a, b = (pd.read_parquet(home / file) for home in (p, q))
            if "annual" in file:
                pd.testing.assert_frame_equal(
                    a, b, check_exact=False, rtol=26 * np.finfo(float).eps, atol=0
                )
            else:
                pd.testing.assert_frame_equal(
                    a.drop(columns="Area"), b.drop(columns="Area"), check_exact=True
                )
                np.testing.assert_array_max_ulp(a.Area, b.Area, maxulp=1)
    else:
        assert not bad, (p, q, bad)
    return len(files) - len(bad)


def standard(p, stats, x, preset=0):
    h = stats["hill"]
    rates = pd.read_csv(
        io.BytesIO(
            subprocess.check_output([ARCHIVE / "hours", p / f"hills/{h}/H{h}.hbp"])
        )
    )
    days = x.index
    values = np.zeros((len(days), 24))
    if len(rates):
        pivot = rates.pivot(
            index=["year", "julian"], columns="hour", values="surface_m3"
        )
        ix = pd.MultiIndex.from_arrays([days.year, days.day_of_year])
        assert (
            pivot.columns.tolist() == list(range(1, 25)) and pivot.index.isin(ix).all()
        )
        values = pivot.reindex(ix, fill_value=0).to_numpy() * 1000 / stats["area"]
    assert (values >= 0).all()
    np.testing.assert_allclose(
        values.sum(axis=1),
        x.surface,
        rtol=5 * np.finfo("f").eps,
        atol=24e-6 / stats["area"],
    )
    x["peak"] = values.max(axis=1)
    x["hour"] = np.where(x.peak > 0, values.argmax(axis=1) + 1, 0)
    lines = (p / "err").read_text().splitlines()

    def logged(name, fields):
        return pd.DataFrame(
            [s.split(",")[1:] for s in lines if s.startswith(name + ",")],
            columns=fields.split(),
        ).apply(pd.to_numeric)

    a = logged("PAIR", "year day passes rate worst net supply ret volume")
    whole = logged("WHOLE", "year day blocked residual area")
    cycles = logged("CYCLE", "year day pass_index period cell hour delta_m")
    for tab in [a, whole]:
        assert np.array_equal(tab.year, days.year) and np.array_equal(
            tab.day, days.day_of_year
        )
        assert np.isfinite(tab).all().all()
    np.testing.assert_allclose(whole.area, stats["area"], rtol=2 * np.finfo("f").eps)
    if preset:
        forced = (whole.year == 1997) & (whole.day == 2)
        assert whole.loc[forced, "blocked"].to_list() == [preset]
        whole.loc[forced, "blocked"] = 0
    active = whole.blocked > 0
    assert (
        whole.loc[active, ["year", "day"]].reset_index(drop=True).values.tolist()
        == cycles[["year", "day"]].drop_duplicates().values.tolist()
    )
    if len(cycles):
        assert (cycles.delta_m > 0).all()
    for key in ["year", "day", "pass_index", "period", "cell", "hour"]:
        cycles[key] = cycles[key].astype(int)
    cycles["delta_mm"] = cycles.pop("delta_m") * 1000
    residual = whole.residual * 1000 / whole.area
    stats.update(
        passes=a.passes.mean(),
        max_passes=a.passes.max(),
        repeat_days=(a.passes > 1).sum(),
        cycle_days=active.sum(),
        cycles=len(cycles),
        max_delta=cycles.delta_mm.max() if len(cycles) else 0,
        max_kh_dt=a.rate.max(),
        column_worst_mm=1000 * a.worst.max(),
        column_drift_mm=1000 * a.net.sum() / whole.area.iat[0],
        day_worst_mm=residual.abs().max(),
        drift_mm=residual.sum(),
        worst_day=days[residual.abs().idxmax()].date(),
    )
    return cycles


def measure(job):
    root, g, b, h, m, tag = job
    p = trial(root, g, b, h, m)
    assert (p / "exit").read_text().strip() == "0", p
    if g == "localplane":
        # Synthetic planes are 80 m x 160 m in both climates.
        assert h == 1 and PANEL.at[(b, h), "area_m2"] == 12800
    if root == ARCH:
        table = pd.read_csv(HERE.parent / "d6_coupled/records.csv")
        (stats,) = table[
            (table.grid == g) & (table.basin == b) & (table.hill == h)
        ].to_dict("records")
        base = p / "hills" / str(h)
        for name in ["wat", "pass", "hbp"]:
            path = base / (
                f"H{h}.hbp" if name == "hbp" else f"interchange/H.{name}.parquet"
            )
            assert digest(path) == stats[name]
    else:
        stats = load(p)
    x = pd.read_parquet(p / "daily.parquet")
    cycles = pd.DataFrame()
    if m == "S":
        cycles = standard(p, stats, x)
    else:
        stats.update(
            day_worst_mm=1000 * abs(stats["hill_worst"]) / stats["area"],
            drift_mm=1000 * stats["hill_drift"] / stats["area"],
        )
    z = x.loc["1982" : ("2002" if b == "cedar" else "2025")]
    yrs = z.index.year.nunique()
    rates = z[TERMS].sum() / yrs
    meta = {"basin": b, "hill": h, "mode": m, "trial": tag}
    stats.update(
        **meta,
        **rates.to_dict(),
        peak=z.peak.max(),
        full_surface=x.surface.sum(),
        full_et=x.et.sum(),
        full_delivery=x.delivery.sum(),
        jas=z[z.index.month.isin([7, 8, 9])].et.sum() / yrs,
    )
    if (p / "binary").exists():
        stats["binary"] = (p / "binary").read_text().strip()
    if tag == "cascade":
        stats["equal_files"] = checksame(
            p, trial(root / "serial", "cascade", b, h, "S")
        )
    if tag in ("group2", "joined", "repeat", "single"):
        target = (
            trial(ROOT, "source", b, h, m)
            if tag == "single"
            else trial(
                ARCH if m == "D" else root, "flux" if m == "D" else "local", b, h, m
            )
        )
        stats["equal_files"] = checksame(p, target, tag == "group2" and h == 101)
    if m == "S" and tag == "field" and b == "cedar":
        checksame(p, trial(root, "flux", b, h, m))
    if tag == "field" and m == "S" and b == "blackwood":
        orig = trial(root, "flux", b, h, m)
        assert (
            orig / "exit"
        ).read_text().strip() == "1" and "unsettled standard return" in (
            orig / "err"
        ).read_text()
    return meta, stats, x, cycles.assign(**meta)


def jobs(w):
    for b, h in FIELDS:
        yield ARCH, "flux", b, h, "D", "field"
        yield w, "local", b, h, "S", "field"
        if (w / "newcascade").exists():
            checksame(trial(w, "cascade", b, h, "S"), trial(w, "newcascade", b, h, "S"))
            yield w, "newcascade", b, h, "S", "cascade"
        else:
            yield w, "cascade", b, h, "S", "cascade"
        yield w / "season", "local", b, h, "S", "season"
        yield w, "single", b, h, "S", "single"
        if (b, h) in (FIELDS[0], FIELDS[2]):
            yield w, "localrepeat", b, h, "S", "repeat"
        if b == "blackwood":
            yield w / "wide", "local", b, h, "S", "wide"
    for g in ["shallow", "deepen"]:
        yield w, g, "blackwood", 101, "D", g
        yield w, "local" + g, "blackwood", 101, "S", g
    for b, h in FIELDS[1:3]:
        for m in "DS":
            for g in ["group2", "group4", "joined"]:
                yield w, "local" + g, b, h, m, g


def compare(a, b):
    first = a.index[(a != b).any(axis=1)]
    rows = []
    for k in [*TERMS, "stock", "peak"]:
        diff = a[k] - b[k]
        i = diff.abs().idxmax()
        changed = diff.index[diff != 0]
        rows.append(
            {
                "field": k,
                "first_any": str(first[0].date()) if len(first) else "",
                "first": str(changed[0].date()) if len(changed) else "",
                "date": str(i.date()),
                "trial_value": a.at[i, k],
                "ref_value": b.at[i, k],
                "worst": diff[i],
                "total": diff.sum() if k in TERMS else None,
            }
        )
    return pd.DataFrame(rows)


def main(w):
    annual = []
    cycles = []
    frames = {}
    changes = []
    events = []
    grouped = []
    with ThreadPoolExecutor(5) as pool:
        for meta, s, x, c in pool.map(measure, jobs(w)):
            annual.append(s)
            if len(c):
                cycles.append(c)
            key = tuple(meta.values())
            frames[key] = x
            b, h, m, t = key
            if t in ("group2", "group4", "joined"):
                ref = frames[b, h, m, "field"]
                for label, months in [("year", range(1, 13)), ("summer", [7, 8, 9])]:

                    def total(a, months=months):
                        mask = a.index.month.isin(months)
                        return a.loc[mask, "et"].groupby(a.index[mask].year).sum()

                    original = total(ref)
                    diff = total(x) - original
                    assert (diff[original == 0] == 0).all()
                    pct = 100 * diff / original.mask(original == 0, 1)
                    i = pct.abs().idxmax()
                    grouped.append(
                        {
                            **meta,
                            "period": label,
                            "year": i,
                            "reference": original.at[i],
                            "change": diff.at[i],
                            "percent": pct.at[i],
                        }
                    )
                    if t != "group4":
                        assert abs(pct.at[i]) <= 0.1
            if t != "field":
                changes.append(compare(x, frames[b, h, m, "field"]).assign(**meta))
            elif m == "S":
                changes.append(compare(x, frames[b, h, "D", "field"]).assign(**meta))
            if (
                b == "blackwood"
                and h == 101
                and t not in ["single", "repeat", "joined", "group2"]
            ):
                events.append(
                    x.loc["1997-01-01":"1997-01-07"]
                    .rename_axis("date")
                    .reset_index()
                    .assign(**meta)
                )
    out = HERE
    keep = [
        "basin",
        "hill",
        "mode",
        "trial",
        "columns",
        "area",
        "steps",
        "max_kh_dt",
        "cpu_s",
        "rss_kib",
        "passes",
        "max_passes",
        "repeat_days",
        "cycles",
        "cycle_days",
        "max_delta",
        "column_worst_mm",
        "column_drift_mm",
        "day_worst_mm",
        "drift_mm",
        "worst_day",
        "et",
        "jas",
        "surface",
        "lateral",
        "basal",
        "base",
        "delivery",
        "peak",
        "full_surface",
        "full_et",
        "full_delivery",
        "equal_files",
        "wat",
        "pass",
        "hbp",
        "binary",
    ]
    summary = pd.DataFrame(annual).reindex(columns=keep)
    summary["steps"] = 8
    save(summary, out / "field.csv")
    save(pd.DataFrame(grouped), out / "field_et.csv")
    save(pd.concat(cycles), out / "cycles.csv")
    save(pd.concat(changes), out / "changes.csv")
    save(pd.concat(events), out / "storm.csv")
    print(
        summary.query("trial in ('field','wide','group4','shallow','deepen')")[
            [
                "basin",
                "hill",
                "mode",
                "trial",
                "columns",
                "passes",
                "max_passes",
                "cycles",
                "cycle_days",
                "day_worst_mm",
                "drift_mm",
                "et",
                "surface",
                "lateral",
                "basal",
                "delivery",
                "peak",
            ]
        ]
        .round(5)
        .to_string()
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
