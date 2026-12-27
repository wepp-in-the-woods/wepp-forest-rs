"""Daily budgets, antecedents, terminal hydrographs and first contact changes."""

import hashlib
import io
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from replay import RULES, selected, source

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "20261226_hourly_snowpack/roots")
)
from extract import read

PERIODS = {
    "cedar": [("1994-10-26", "1994-10-27"), ("1999-11-25", "1999-11-25")],
    "blackwood": [("1997-01-01", "1997-01-01")],
}


def load(home, r, work):
    basin, h, n = r["basin"], r["hill"], int(r["soil_cells"])
    folder = home / f"hills/{h}"
    dates = pd.date_range(
        "1980-01-01", "2003-12-31" if basin == "cedar" else "2025-12-31"
    )
    w = read(
        folder / "interchange/H.wat.parquet",
        [
            "Area",
            "OFE",
            "Ep",
            "Es",
            "Er",
            "RM",
            "Dp",
            "SoilWaterTotal",
            "ProfileWPStore",
            "frozwt",
            "Snow-Water",
        ],
        dates,
    )
    p = read(
        folder / "interchange/H.pass.parquet", ["runvol", "sbrunv", "gwbfv"], dates
    )
    area = w["Area"][0].astype(float)
    assert (
        len(area) == n
        and (w["Area"] == area).all()
        and (w["OFE"] == np.arange(1, n + 1)).all()
    )
    total = area.sum()

    def mean(v):
        return (v * area).sum(axis=1) / total

    x = pd.DataFrame(index=dates)
    for name, v in [
        ("soil", w["SoilWaterTotal"] - w["ProfileWPStore"]),
        ("ice", w["frozwt"]),
        ("swe", w["Snow-Water"]),
        ("et", w["Ep"] + w["Er"] + w["Es"]),
        ("liquid", w["RM"]),
        ("basal", w["Dp"]),
    ]:
        x[name] = mean(v)
    for name, v in zip(["surface", "lateral", "base"], ["runvol", "sbrunv", "gwbfv"]):
        x[name] = p[v][:, 0].astype(float) * 1000 / total
    x["delivery"] = x.surface + x.lateral + x.base
    log = home / f"{h}.err"
    first = None
    sides = {}
    checks = {}

    def roots():
        nonlocal first
        with log.open("rb") as f:
            for line in f:
                if line.startswith(b"ROOT,"):
                    yield line[5:]
                elif line.startswith(b"FIRST,") and first is None:
                    first = line.decode().strip().split(",")[1:]
                elif line.startswith(b"F,"):
                    _, y, j, i, t, q, *_rest = line.split(b",", 6)
                    if int(i) == n:
                        sides[int(y), int(j), int(t) + 1] = (
                            float(q) * area[-1] * 1000 / total
                        )
                elif line.startswith(b"balance="):
                    k, days, drift, peak, bound, *_ = line.split()
                    assert int(days.split(b"=")[1]) == len(dates)
                    a, b, c = [float(z.split(b"=")[1]) for z in [drift, peak, bound]]
                    assert abs(b) <= c
                    checks[k.decode()] = [abs(a), abs(b)]
                elif line.startswith(b"cost "):
                    timing[:] = list(map(float, line.split()[1:]))

    timing = []
    y, j, i, intercept, ep, carry = (
        np.loadtxt(roots(), delimiter=",", usecols=[0, 1, 2, 8, 9, 10])
        .reshape(len(dates), n, 6)
        .transpose(2, 0, 1)
    )
    assert (
        (y == dates.year.to_numpy()[:, None]).all()
        and (j == dates.day_of_year.to_numpy()[:, None]).all()
        and (i == w["OFE"]).all()
    )
    x["uptake"] = mean(ep - intercept + carry) * 1000
    assert len(checks) == (5 if r["mode"] == "D" else 0)
    path = folder / f"H{h}.hbp"
    hourly = (
        pd.read_csv(
            io.BytesIO(subprocess.check_output([work.parent / "d1/hourly", path]))
        )
        .set_index(["year", "julian", "hour"])
        .surface_m3
    )
    event = {}
    for start, end in PERIODS[basin]:
        rows = []
        for date in pd.date_range(start, end):
            for hour in range(1, 25):
                key = (date.year, date.day_of_year, hour)
                rows.append([hourly.get(key, 0) * 1000 / total, sides[key]])
        event[start] = np.array(rows)
    return (
        x,
        event,
        first,
        {
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "wall_s": timing[0],
            "cpu_s": timing[1] + timing[2],
            "drift_m3": max([c[0] for c in checks.values()], default=None),
            "peak_m3": max([c[1] for c in checks.values()], default=None),
        },
    )


def compare(job):
    work, r = job
    run = r["run"]
    runs, storms, fluxes, changes = [], [], [], []
    for rule in RULES:
        t = 1 if r["target"] == "1" else 2
        home = source(r) if rule == "both" else work / f"{rule}-{t}" / run
        if not (home / f"hills/{r['hill']}/H{r['hill']}.hbp").is_file():
            runs.append({"run": run, "rule": rule, "status": "failed"})
            continue
        x, events, first, meta = load(home, r, work)
        if rule == "both":
            assert meta["sha256"] == r["pass_sha256"]
            ref = x
        if first:
            fluxes.append([run, rule, *first])
        use = x.loc["1982" : "2002" if r["basin"] == "cedar" else "2025"]
        summer = use[use.index.month.isin([7, 8, 9])]
        runs.append(
            {
                "run": run,
                "rule": rule,
                "status": "ok",
                **meta,
                "jas_uptake": summer.uptake.sum() / len(set(summer.index.year)),
                "jas_et": summer.et.sum() / len(set(summer.index.year)),
            }
        )
        for k in ["surface", "lateral", "delivery", "et", "basal", "uptake"]:
            delta = x[k] - ref[k]
            idx = delta.abs().idxmax()
            changed = delta[delta != 0]
            changes.append(
                [
                    run,
                    rule,
                    k,
                    changed.index[0].date() if len(changed) else "",
                    idx.date(),
                    ref.loc[idx, k],
                    x.loc[idx, k],
                    ref[k].sum(),
                    x[k].sum(),
                    delta.sum(),
                ]
            )
        for start, end in PERIODS[r["basin"]]:
            day = pd.Timestamp(start)
            before = day - pd.Timedelta(days=1)
            sep = pd.Timestamp(before.year, 9, 30)
            prior = x.loc[sep + pd.Timedelta(days=1) : before]
            storm = x.loc[start:end]
            surface, side = events[start].T
            # 24 quantized bins per day. Standard additionally accumulates hourly REAL debits.
            for v, col in [(surface, "surface"), (side, "lateral")]:
                np.testing.assert_allclose(
                    v.reshape(-1, 24).sum(axis=1),
                    storm[col],
                    rtol=(32 if r["mode"] == "S" else 5) * np.finfo(np.float32).eps,
                    atol=24e-6 / float(r["area_m2"]),
                )
            storms.append(
                {
                    "run": run,
                    "rule": rule,
                    "date": start,
                    "sept": x.at[sep, "soil"],
                    "opening": x.at[before, "soil"],
                    "closing": x.at[pd.Timestamp(end), "soil"],
                    "prior_lateral": prior.lateral.sum(),
                    "prior_surface": prior.surface.sum(),
                    "dec_lateral": x.loc["1996-12"].lateral.sum()
                    if r["basin"] == "blackwood"
                    else None,
                    "first_peak_hour": int((surface + side).argmax() + 1)
                    if (surface + side).any()
                    else None,
                    "peak": (surface + side).max(),
                    **storm[
                        [
                            "surface",
                            "lateral",
                            "base",
                            "delivery",
                            "liquid",
                            "et",
                            "basal",
                        ]
                    ]
                    .sum()
                    .to_dict(),
                }
            )
    print(run, flush=True)
    return runs, storms, fluxes, changes


def main(work):
    with ProcessPoolExecutor(6) as pool:
        groups = list(pool.map(compare, [(work, r) for r in selected()]))
    for name, items, columns in zip(
        ["runs", "storms", "first", "changes"],
        zip(*groups),
        [
            None,
            None,
            "run rule year julian ofe hour layer donor ice ul receiver lower_ice lower_ul old_down down old_side side",
            "run rule quantity first_day worst_day old_day day old_total total delta",
        ],
    ):
        pd.DataFrame(
            [x for item in items for x in item],
            columns=columns.split() if columns else None,
        ).to_csv(work / f"{name}.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
