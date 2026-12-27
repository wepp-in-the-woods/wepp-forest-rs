"""Match full daily calendars and check distributed water ledgers before reduction."""

import io
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from build import ARCHIVE
from panel import HERE, digest

sys.path.insert(0, str(HERE.parents[1] / "20261226_hourly_snowpack" / "roots"))
from extract import read

META = ["grid", "basin", "hill", "mode", "arm"]
PANEL = pd.read_csv(HERE / "panel.csv").set_index(["basin", "hill"])
STOCK = ["stock", "swe", "ice"]
FLUX = [
    "rain_melt",
    "surface",
    "lateral",
    "base",
    "delivery",
    "basal",
    "et",
    "ep",
    "es",
    "er",
]
DATES = {
    "cedar": [
        ("1994-10-26", 2),
        ("1999-11-25", 1),
        ("1997-03-02", 1),
        ("1999-02-24", 1),
    ],
    "blackwood": [
        ("1990-04-13", 2),
        ("1996-12-01", 31),
        ("1997-01-01", 1),
        ("1997-01-01", 7),
    ],
}


def save(df, path):
    df.to_csv(path, index=False, float_format="%.10g")


def load(base, end=None, *, expect_mass_rejection=False):
    g, b, unit, mode, arm = base.parts[-5:]
    h = int(unit)
    if g == "retry":
        g = "source"
    meta = dict(zip(META, [g, b, h, mode, arm], strict=True))
    days = pd.date_range(
        "1980-01-01", end or ("2003-12-31" if b == "cedar" else "2025-12-31")
    )
    path = base / "hills" / unit
    files = {s: path / "interchange" / f"H.{s}.parquet" for s in ["wat", "pass"]}
    files["hbp"] = path / f"H{h}.hbp"
    stats = {**meta, **{k: digest(v) for k, v in files.items()}}
    with (base / "err").open("rb") as f:
        f.seek(max(0, f.seek(0, 2) - 1024 * 1024))
        log = f.read().decode()
    _, _wall, cpu, system, mem = log.splitlines()[-1].split()
    stats.update(cpu_s=float(cpu) + float(system), rss_kib=int(mem))
    if mode == "D":
        balances = re.findall(
            r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
            log,
        )
        assert {r[0] for r in balances} == {
            "hill",
            "surface",
            "link",
            "soil",
            "lateral",
        }, base
        for k, n, drift, peak, bound in balances:
            assert int(n) == len(days) and abs(float(peak)) <= float(bound)
            stats[k + "_drift"] = float(drift)
            stats[k + "_worst"] = float(peak)
        if arm == "candidate":
            rate = re.search(r"SYNC,true,(\d+),(\S+)", log)
            stats["steps"] = int(rate[1])
            stats["max_kh_dt"] = float(rate[2])
    names = {
        "RM": "rain_melt",
        "Ep": "ep",
        "Es": "es",
        "Er": "er",
        "Dp": "basal",
        "SoilWaterTotal": "stock",
        "Snow-Water": "swe",
        "frozwt": "ice",
    }
    wat = read(files["wat"], ["OFE", "Area", *names], days)
    area = wat["Area"][0].astype(float)
    stats.update(area=area.sum(), columns=len(area))
    info = PANEL.loc[b, h]
    assert np.all(wat["Area"] == area) and np.all(
        wat["OFE"] == 1 + np.arange(len(area))
    )
    np.testing.assert_allclose(area.sum(), info.area_m2, rtol=2 * np.finfo("f").eps)
    if g == "source":
        assert len(area) == info.ofes
    x = pd.DataFrame(
        {key: (wat[k] * area).sum(axis=1) / area.sum() for k, key in names.items()},
        index=days,
    )
    x["et"] = x.ep + x.er + x.es
    p = read(files["pass"], ["runvol", "sbrunv", "gwbfv"], days)
    for k, key in zip(
        ["runvol", "sbrunv", "gwbfv"], ["surface", "lateral", "base"], strict=True
    ):
        assert p[k].shape == (len(days), 1)
        x[key] = p[k][:, 0].astype(float) * 1000 / area.sum()
    x["delivery"] = x.surface + x.lateral + x.base
    if expect_mass_rejection:
        assert (g, b, h, mode, arm, end) == (
            "flux",
            "blackwood",
            61,
            "D",
            "candidate",
            "1981-12-31",
        )
        failed = subprocess.run(
            [ARCHIVE / "hours", files["hbp"]], check=False, capture_output=True
        )
        assert failed.returncode and b"HbpE015" in failed.stderr
    elif mode == "D":
        rows = pd.read_csv(
            io.BytesIO(subprocess.check_output([ARCHIVE / "hours", files["hbp"]]))
        )
        values = np.zeros((len(days), 24))
        if len(rows):
            rates = rows.pivot(
                index=["year", "julian"], columns="hour", values="surface_m3"
            )
            idx = pd.MultiIndex.from_arrays([days.year, days.day_of_year])
            assert (
                rates.columns.tolist() == list(range(1, 25))
                and rates.index.isin(idx).all()
            )
            values = rates.reindex(idx, fill_value=0).to_numpy() * (1000 / area.sum())
        assert (values >= 0).all()
        np.testing.assert_allclose(
            values.sum(axis=1),
            x.surface,
            rtol=5 * np.finfo("f").eps,
            atol=24e-6 / area.sum(),
        )
        x["peak"] = values.max(axis=1)
        x["hour"] = np.where(x.peak > 0, values.argmax(axis=1) + 1, 0)
    assert np.isfinite(x).all().all()
    x.to_parquet(base / "daily.parquet")
    return stats


def screen(w):
    rows = []
    for path in sorted((w / "screen").glob("*/*/D/candidate/err")):
        b, h = path.parts[-5:-3]
        assert (path.parent / "exit").read_text().strip() == "0"
        body = path.read_text().splitlines()
        dx = [float(s.split(",")[1]) for s in body if s.startswith("GRID,")]
        strips = sum(int(s.split(",")[2]) for s in body if s.startswith("GRID,"))
        data = [s.split(",")[1:] for s in body if s.startswith("RATE,")]
        kh = np.array([float(r[2]) for r in data])
        same = np.array([r[3] == "true" for r in data])
        ok = np.array([r[4] == "true" for r in data])
        assert np.array_equal(ok, same & (kh <= 0.5))
        rows.append(
            {
                "basin": b,
                "hill": int(h),
                "columns": len(dx),
                "strips": strips,
                "dx_min": min(dx),
                "dx_max": max(dx),
                "layers": len(kh),
                "same": same.sum(),
                "eligible": ok.sum(),
                "fast": (kh > 0.5).sum(),
                "fallback": (same & ~ok).sum(),
                "max_kh_dt": kh.max(),
            }
        )
    out = pd.DataFrame(rows).sort_values(["basin", "hill"])
    assert len(out) == 75 and out["columns"].sum() == len(pd.read_csv(w / "grid.csv"))
    save(out, w / "rates.csv")


def statistics(w, inv):
    yearly = []
    comparison = []
    events = []
    summary = []
    for (g, b, m), group in inv.groupby(["grid", "basin", "mode"]):
        if g not in ["fine", "source"]:
            continue
        whole = {}
        for h, arms in group.groupby("hill"):
            if len(arms) != 2:
                continue
            pair = {}
            for r in arms.itertuples():
                base = w / g / b / str(h) / m / r.arm
                if (base / "exit").read_text().strip() != "0":
                    base = w / "retry" / b / str(h) / m / r.arm
                x = pd.read_parquet(base / "daily.parquet")
                pair[r.arm] = x
                if g == "source":
                    v = x[FLUX + STOCK] * r.area
                    whole[r.arm] = whole.get(r.arm, 0) + v
                use = x.loc["1982" : "2002" if b == "cedar" else "2025"]
                annual = use[FLUX].groupby(use.index.year).sum()
                summer = use[use.index.month.isin([7, 8, 9])]
                for k in STOCK:
                    annual[k] = use[k].groupby(use.index.year).last()
                for k in ["et", "ep", "es", "er", "delivery"]:
                    annual["jas_" + k] = summer[k].groupby(summer.index.year).sum()
                annual["sept_stock"] = summer.stock.groupby(summer.index.year).last()
                meta = {"grid": g, "basin": b, "hill": h, "mode": m, "arm": r.arm}
                summary.append({**meta, **annual.mean().to_dict()})
                for day, span in DATES[b]:
                    sub = x.loc[day:].iloc[:span]
                    ev = dict(
                        **meta,
                        start=day,
                        days=span,
                        opening=x.stock.loc[:day].iloc[-2],
                        closing=sub.stock.iloc[-1],
                        **sub[FLUX].sum().to_dict(),
                    )
                    if m == "D":
                        ev.update(
                            peak=sub.peak.max(),
                            peak_date=sub.peak.idxmax().date()
                            if sub.peak.max()
                            else None,
                            hour=sub.hour.loc[sub.peak.idxmax()],
                        )
                    events.append(ev)
            for k in FLUX + STOCK + (["peak"] if m == "D" else []):
                y, z = pair["legacy"][k], pair["candidate"][k]
                delta = z - y
                i = delta.abs().idxmax()
                changed = delta[delta != 0]
                comparison.append(
                    {
                        "grid": g,
                        "basin": b,
                        "hill": h,
                        "mode": m,
                        "field": k,
                        "first": changed.index[0].date() if len(changed) else None,
                        "worst": i.date() if len(changed) else None,
                        "legacy": y[i],
                        "candidate": z[i],
                        "delta": delta[i],
                        "total": delta.sum() if k in FLUX else None,
                    }
                )
        if g == "source" and len(group) == 2 * len(PANEL.loc[b]):
            for arm, t in whole.items():
                y = (t / PANEL.loc[b].area_m2.sum()).loc[
                    "1982" : "2002" if b == "cedar" else "2025"
                ]
                for year, v in y.groupby(y.index.year):
                    summer = v[v.index.month.isin([7, 8, 9])]
                    yearly.append(
                        dict(
                            basin=b,
                            mode=m,
                            arm=arm,
                            year=year,
                            **v[FLUX].sum().to_dict(),
                            sept_stock=summer.stock.iloc[-1],
                            jas_et=summer.et.sum(),
                            jas_delivery=summer.delivery.sum(),
                            **v[STOCK].iloc[-1].to_dict(),
                        )
                    )
    for name, rows in [
        ("annual", summary),
        ("years", yearly),
        ("events", events),
        ("extremes", comparison),
    ]:
        save(pd.DataFrame(rows), w / (name + ".csv"))


def main(w):
    screen(w)
    folders = [
        p.parent
        for g in ["source", "retry", "fine", "repeat", "clock"]
        for p in sorted((w / g).glob("*/*/*/*/exit"))
        if p.read_text().strip() == "0"
    ]
    with ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(load, folders))
    inv = pd.DataFrame(rows).sort_values(META)
    save(inv, w / "records.csv")
    statistics(w, inv)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
