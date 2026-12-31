"""Pair identical decks, verify transfers and resolve the two grid changes."""

import hashlib
import io
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from run import HERE, HILLS

sys.path.insert(0, str(HERE.parent / "spacing"))
from budgets import balances, events
from extract import read

sys.path.insert(0, str(HERE.parent / "drainage"))
from column import records


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def control(old, new):
    for name in ("trial", "study-arm", "inflow", "runs"):
        assert (old / name).samefile(new / name)
    for path in ("H1.hbp", "interchange/H.wat.parquet", "interchange/H.pass.parquet"):
        assert digest(old / "hills/1" / path) == digest(new / "hills/1" / path)


def hydrograph(home, b, h, n, tool, x, area):
    path = home / f"hills/{h}/H{h}.hbp"
    text = subprocess.check_output([tool, path])
    surface = (
        pd.read_csv(io.BytesIO(text)).set_index(["year", "julian", "hour"]).surface_m3
    )
    traces = {}
    # Each row contributes its own volume. Internal transfers cancel across the hill.
    for r in records(home, b, h, n):
        key = r["year"], r["julian"], r["hour"]
        row = traces.setdefault(key, np.zeros(8))
        row += r["area"] * np.array(
            [
                r["opening"].sum(),
                r["close"].sum(),
                r["input"].sum(),
                r["total"],
                r["ret"],
                r["seep"],
                r["sink"].sum(),
                r["total"] if r["ofe"] == n else 0.0,
            ]
        )
    frames = []
    for y, j in sorted({k[:2] for k in traces}):
        day = pd.to_datetime(f"{y}{j:03}", format="%Y%j")
        data = (
            pd.DataFrame(
                [traces[y, j, t] for t in range(1, 25)],
                columns=[
                    "opening",
                    "close",
                    "received",
                    "draw",
                    "returned",
                    "seep",
                    "sink",
                    "lateral",
                ],
            )
            * 1000
            / area
        )
        data["date"] = day.date()
        data["hour"] = np.arange(1, 25)
        data["surface"] = [
            surface.get((y, j, t), 0.0) * 1000 / area for t in range(1, 25)
        ]
        data["intake"] = data.received - data.draw + data.lateral
        data["error"] = (
            data.opening
            + data.intake
            - data.lateral
            - data.returned
            - data.seep
            - data.sink
            - data.close
        )
        assert data.error.abs().max() < 1e-8
        # PASS volumes are single precision at write time. HBP also scales to 1e-9 m3.
        for name in ("surface", "lateral"):
            np.testing.assert_allclose(
                data[name].sum(),
                x.loc[day, name],
                atol=1e-6 / area,
                rtol=4 * np.finfo(np.float32).eps,
                err_msg=f"{home}/{h} {day} {name}",
            )
        frames.append(data)
    return pd.concat(frames, ignore_index=True)


def load(job):
    home, b, h, mode, target, work = job
    plane = h == 1
    out = home / f"hills/{h}"
    key = f"{b}-{h}-{home.name}-{target}"
    x = pd.read_parquet(home / ("day.parquet" if plane else f"{h}.parquet"))
    dates = pd.date_range("1980-01-01", "2003-12-31" if b == "cedar" else "2025-12-31")
    assert x.index.equals(dates) and x.delivery.notna().all()
    layers = read(out / "interchange/H.wat.parquet", ["OFE", "Area"], dates)
    n = layers["Area"].shape[1]
    assert np.all(layers["OFE"] == np.arange(1, n + 1))
    assert np.all(layers["Area"] == layers["Area"][0])
    area = layers["Area"][0].sum()
    sha = digest(out / f"H{h}.hbp")
    if not plane:
        meta = pd.read_csv(home / f"{h}.csv")
        assert (meta.pass_sha256 == sha).all()
        np.testing.assert_allclose(meta.area_m2.sum(), area, rtol=1e-8)
        if target != 1:
            old = pd.read_csv(HERE.parent / "drainage/passes.csv")
            assert (
                sha
                == old.query(
                    "basin==@b and mode==@mode and hill==@h and arm=='room'"
                ).sha256.item()
            )
    elif target != 1 or n == 80:
        old = pd.read_csv(
            HERE.parent / ("spacing" if n < 80 else "invariance") / "audit.csv"
        )
        assert (
            sha
            == old.query(
                "basin==@b and mode==@mode and n==@n and arm=='room'"
            ).pass_sha256.item()
        )
    with (home / f"{h}.err").open() as f:
        first = f.readline()
    if mode == "D":
        assert f" target_m={target} " in first
    slope = (home / f"runs/p{h}.slp").read_text().splitlines()
    assert int(slope[1]) == n
    lengths = np.array([float(line.split()[1]) for line in slope[3::2]])
    cells = int(np.ceil(lengths / target).sum()) if mode == "D" else None
    last = 2002 if b == "cedar" else 2025
    use = x.loc["1982" : str(last)]
    summer = use[use.index.month.isin([7, 8, 9])]
    names = ["liquid", "et", "uptake", "surface", "lateral", "base", "delivery"]
    years = last - 1981
    row = dict(
        basin=b,
        hill=h,
        mode=mode,
        target=target,
        soil_cells=n,
        surface_cells=cells,
        area_m2=area,
        pass_sha256=sha,
        **(balances(home / f"{h}.err", b) if mode == "D" else {}),
        **(use[names].sum() / years).to_dict(),
        jas_et=summer.et.sum() / years,
        jas_uptake=summer.uptake.sum() / years,
        jas_stock=summer.storage.mean(),
    )
    event = events(x, b).reset_index()
    hourly = (
        hydrograph(home, b, h, n, work / "hourly", x, area) if mode == "D" else None
    )
    return key, row, x, event, hourly


def main(planes, fine, field, work):
    jobs = []
    for b, hills in HILLS.items():
        for mode in "DS":
            for n in (20, 40, 80):
                old = (fine if n == 80 else planes) / b / f"{mode}-room-{n}"
                jobs.append((old, b, 1, mode, 2 if mode == "D" else 0, work))
                new = work / b / old.name
                if mode == "D" and n != 80:
                    for name in ("trial", "study-arm", "inflow", "runs"):
                        assert (old / name).samefile(new / name)
                    jobs.append((new, b, 1, mode, 1, work))
                elif (mode == "S" and n == 40) or (
                    b == "blackwood" and mode == "D" and n == 80
                ):
                    control(old, new)
            for h in hills:
                src = field / b / f"{mode}-room"
                jobs.append((src, b, h, mode, 2 if mode == "D" else 0, work))
                if mode == "D":
                    dst = work / "field" / b / src.name
                    for name in ("trial", "study-arm", "inflow", "runs"):
                        assert (src / name).samefile(dst / name)
                    jobs.append((dst, b, h, mode, 1, work))
    with ProcessPoolExecutor(8) as pool:
        runs = list(pool.map(load, jobs))
    index = {
        (r["basin"], r["hill"], r["mode"], r["soil_cells"], r["target"]): key
        for key, r, *_ in runs
    }
    assert len(index) == len(runs)
    all_daily = {k: x for k, _, x, _, _ in runs}
    diffs = []
    for (b, h, m, n, t), key in index.items():
        comparisons = []
        if t == 1:
            comparisons.append(("surface", index[b, h, m, n, 2]))
        if h == 1 and n > 20:
            prior = 1 if m == "D" and n == 80 else t
            comparisons.append(
                ("soil" if m == "D" else "standard", index[b, h, m, n // 2, prior])
            )
        for kind, ref in comparisons:
            for name in ("surface", "lateral", "delivery", "et"):
                x, y = all_daily[key][name], all_daily[ref][name]
                delta = x - y
                day = delta.abs().idxmax()
                diffs.append(
                    {
                        "test": kind,
                        "run": key,
                        "reference": ref,
                        "quantity": name,
                        "total_mm": x.sum(),
                        "reference_mm": y.sum(),
                        "delta_mm": delta.sum(),
                        "date": day.date(),
                        "day_mm": x[day],
                        "ref_day_mm": y[day],
                        "day_delta_mm": delta[day],
                    }
                )
    # Track the two equal-surface histories back to the start of the water year.
    prior = []
    for n, t in [(40, 1), (80, 2)]:
        key = index["blackwood", 1, "D", n, t]
        x = all_daily[key]
        window = x.loc[
            "1996-10-01":"1997-01-07",
            ["liquid", "et", "surface", "lateral", "seepage", "storage", "swe"],
        ].copy()
        window["opening"] = x.storage.shift()
        window["other_change"] = (
            window.liquid
            - window.et
            - window.surface
            - window.lateral
            - window.seepage
            + window.opening
            - window.storage
        )
        prior.append(window.assign(run=key).rename_axis("date").reset_index())
    for name, frame in [
        ("antecedent", pd.concat(prior)),
        ("runs", pd.DataFrame([dict(run=k, **r) for k, r, *_ in runs])),
        ("events", pd.concat([e.assign(run=k) for k, _, _, e, _ in runs])),
        (
            "hourly",
            pd.concat([a.assign(run=k) for k, _, _, _, a in runs if a is not None]),
        ),
        ("differences", pd.DataFrame(diffs)),
    ]:
        frame.to_csv(work / f"{name}.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
