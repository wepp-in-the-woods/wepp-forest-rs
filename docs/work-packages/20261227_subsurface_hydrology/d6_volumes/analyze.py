"""Reduce completed histories without modifying the D6 input archives."""

import re
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
from run import ARMS, CASES, archive, digest, executable, grades, output

# isort: split
from results import FLUX, PANEL, load, save
from verify_speed import identity


def groups():
    for b, h in CASES:
        for stage in ["wet0", "full1"]:
            for a in ARMS:
                yield stage, b, h, a
        if h != 581:
            for stage in ["uniform", "local"]:
                for a in ["2", "4", "8"]:
                    yield stage, b, h, a
        if h in [101, 561]:
            for stage in ["reverse", "swap"]:
                yield stage, b, h, "8"
        for stage in ["repeat1", "repeat2"]:
            for a in ["base", "fast", "2"]:
                yield stage, b, h, a


def check(root, stage, b, h, a):
    home = root / stage / b / str(h) / "D" / a
    ref = archive(b, h)
    exe, sha = executable(root, a, stage)
    assert (home / "binary").read_text().strip() == sha == digest(exe)
    assert (home / "exit").read_text().strip() == "0"
    deck = ref / "runs"
    name = f"p{h}.run.toml"
    parent = tomllib.loads((deck / name).read_text())
    short = stage == "wet0"
    if short:
        parent["years"] = 1
    else:
        assert (home / "runs").samefile(deck)
    assert parent == tomllib.loads((home / "runs" / name).read_text())
    names = [v for v in parent["inputs"].values() if isinstance(v, str)]
    assert all((home / "runs" / v).samefile(deck / v) for v in names)
    inputs = identity({v: digest(home / "runs" / v) for v in names + [name]})
    for f in ["trial", "inflow", "study-arm"]:
        assert (home / f).read_bytes() == (ref / f).read_bytes()
    lines = (home / "err").read_text()
    count = int(a) if a.isdigit() else 1
    if a.isdigit():
        assert f"VOLUMES,{count}\n" in lines
    graded = stage in ("uniform", "local", "reverse", "swap")
    control = "cascade" if graded else "integrated"
    assert (home / "sync").read_text().strip() == f"2 8 {control}"
    rate = re.search(r"SYNC,(true|false),8,(\S+)", lines)
    assert rate and rate[1] == ("false" if graded else "true")
    grid = [r for r in lines.splitlines() if r.startswith("GRID,")]
    assert grid == [
        r for r in (ref / "err").read_text().splitlines() if r.startswith("GRID,")
    ]
    assert len(grid) == PANEL.loc[b, h].ofes
    nstrip = sum(int(r.split(",")[2]) for r in grid)
    days = 366 if short else 8766 if b == "cedar" else 16802
    balance = re.findall(
        r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
        lines,
    )
    assert len(balance) == 5 and {r[0] for r in balance} == {
        "surface",
        "hill",
        "soil",
        "link",
        "lateral",
    }
    for label, n, drift, worst, bound in balance:
        assert int(n) == days and abs(float(worst)) <= float(bound)
        if label == "hill":
            err = float(worst)
            cumulative = float(drift)
    cost, wall, user, system, rss = lines.splitlines()[-1].split()
    files = output(home)
    assert cost == "cost" and len(files) == 11
    if count == 1:
        assert files == output(home.parent / "base" if short else ref)
    if stage.startswith("repeat") or (stage == "uniform" and a == "2"):
        assert files == output(root / "full1" / b / str(h) / "D" / a)
    if graded:
        _mean, _physical, ratios = grades(deck / parent["inputs"]["slope"], count)
        if stage == "reverse":
            ratios.reverse()
        if stage == "swap":
            ratios[0], ratios[-1] = ratios[-1], ratios[0]
        if stage == "uniform":
            ratios = [1.0] * count
        np.testing.assert_array_equal(ratios, np.loadtxt(home / "factors"))
    return {
        "basin": b,
        "hill": h,
        "stage": stage,
        "arm": a,
        "n": count,
        "ofes": len(grid),
        "strips": nstrip,
        "days": days,
        "cpu": int((home / "core").read_text()),
        "wall_s": float(wall),
        "cpu_s": round(float(user) + float(system), 2),
        "rss_kib": int(rss),
        "max_k_dt": float(rate[2]),
        "worst_m3": err,
        "drift_m3": cumulative,
        "deck": inputs,
        "result": identity(files),
        "binary": sha,
    }


def main(root, part):
    records = []
    summaries = []
    differences = []
    slopes = []
    for stage, b, h, a in groups():
        if (part == "repeat") != stage.startswith("repeat"):
            continue
        records.append(check(root, stage, b, h, a))
        if stage.startswith("repeat") or stage == "wet0" or a in ("fast", "base"):
            continue
        home = root / stage / b / str(h) / "D" / a
        if stage == "local":
            mean, physical, ratios = grades(home / "runs" / f"p{h}.slp", int(a))
            for i, (s, f) in enumerate(zip(physical, ratios, strict=True)):
                slopes.append(
                    {
                        "basin": b,
                        "hill": h,
                        "n": int(a),
                        "position": i + 1,
                        "mean": mean,
                        "local": s,
                        "factor": f,
                    }
                )
        load(home)
        x = pd.read_parquet(home / "daily.parquet")
        base = pd.read_parquet(root / "full1" / b / str(h) / "D/1/daily.parquet")
        assert (
            base.index.equals(x.index)
            and x[["surface", "lateral", "base", "stock", "ice", "swe"]].min().min()
            >= 0
        )
        y = x.loc["1982" : "2002" if b == "cedar" else "2025"]
        event = "1997-01-01" if b == "blackwood" else "1999-11-25"
        keys = {"basin": b, "hill": h, "stage": stage, "n": int(a)}
        values = {**keys, **y[FLUX].groupby(y.index.year).sum().mean().to_dict()}
        values.update(
            summer_et=y.et[y.index.month.isin([7, 8, 9])].sum()
            / y.index.year.nunique(),
            sept_stock=y.stock[(y.index.month == 9) & (y.index.day == 30)].mean(),
            dec_stock=y.stock[(y.index.month == 12) & (y.index.day == 31)].mean(),
            event=event,
            opening=x.stock.shift()[event],
            **{
                "event_" + k: x.loc[event, k]
                for k in [
                    "rain_melt",
                    "surface",
                    "lateral",
                    "base",
                    "delivery",
                    "peak",
                    "hour",
                ]
            },
        )
        summaries.append(values)
        for control, other in [("source", base)] + (
            [
                (
                    "uniform",
                    pd.read_parquet(
                        root / "uniform" / b / str(h) / "D" / a / "daily.parquet"
                    ),
                )
            ]
            if stage in ["local", "swap", "reverse"]
            else []
        ):
            for key in [*FLUX, "peak", "stock", "ice", "swe"]:
                delta = x[key] - other[key]
                active = delta.ne(0)
                dates = delta[active].index
                t = delta.abs().idxmax()
                differences.append(
                    {
                        **keys,
                        "reference": control,
                        "field": key,
                        "first": dates[0].date() if len(dates) else "",
                        "date": t.date() if len(dates) else "",
                        "largest": delta[t],
                        "total": delta.sum() if key in FLUX else None,
                        "final": delta.iloc[-1],
                    }
                )
    costs = pd.DataFrame(records)
    save(costs, root / f"{part}.csv")
    if part == "repeat":
        orig = pd.read_csv(root / "runs.csv")
        data = pd.concat(
            [
                orig[(orig.stage == "full1") & orig.arm.isin(["2", "fast", "base"])],
                costs,
            ]
        )
        grouped = data.groupby(["basin", "hill", "arm"])
        assert (
            grouped.cpu.nunique().eq(3).all() and grouped.result.nunique().eq(1).all()
        )
        stats = grouped.agg(
            wall_s=("wall_s", "median"),
            cpu_s=("cpu_s", "median"),
            rss_kib=("rss_kib", "max"),
        ).reset_index()
        save(stats, root / "timing.csv")
        print(stats.to_string(index=False))
    else:
        save(pd.DataFrame(summaries), root / "profiles.csv")
        save(pd.DataFrame(differences), root / "differences.csv")
        save(pd.DataFrame(slopes), root / "grades.csv")
    print(costs[["worst_m3", "drift_m3", "max_k_dt"]].abs().max())


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2])
