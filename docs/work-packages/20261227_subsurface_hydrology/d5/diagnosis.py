"""Locate the antecedent and storm components of the soil-grid differences."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from planes_run import home, jobs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d2"))
from measure import PERIODS, read


def profile(job):
    work, j = job
    basin, _, _, _, n, _ = j
    root = home(work, j)
    label = str(root.relative_to(work))
    days = pd.read_parquet(root / "summary.parquet")
    wat = read(
        root / "hills/1/interchange/H.wat.parquet",
        ["SoilWaterTotal", "ProfileWPStore", "frozwt"],
        days.index,
    )
    stock = wat["SoilWaterTotal"].astype(float) - wat["ProfileWPStore"]
    steps = {}
    with (root / "1.err").open("rb") as stream:
        for line in stream:
            if line[:2] not in [b"W,", b"K,", b"P,", b"F,"]:
                continue
            tag, y, d, i, h, rest = line.split(b",", 5)
            key = (int(y), int(d), int(h), int(i) - 1)
            steps.setdefault(key, {})[tag] = np.fromstring(rest, sep=",")
    result = []
    for start, end in PERIODS[basin]:
        begin = pd.Timestamp(start)
        before = begin - pd.Timedelta(days=1)
        sept = pd.Timestamp(before.year, 9, 30)
        prior = days.loc[sept + pd.Timedelta(days=1) : before]
        storm = days.loc[start:end]
        # area means across matched physical strips, m converted to mm.
        band = np.arange(n) * 4 // n
        totals = np.zeros((n, 7))
        peak = np.zeros(n)
        interior = np.zeros(n)
        for date in storm.index:
            for h in range(24):
                for i in range(n):
                    r = steps[date.year, date.day_of_year, h, i]
                    w, k, p, f = (r[a] for a in [b"W", b"K", b"P", b"F"])
                    _raw, ice, fc, _, ul = w[3:].reshape(-1, 5).T
                    ul, fc = (a.astype(np.float32).astype(float) for a in [ul, fc])
                    close, draw = f[2:].reshape(-1, 2).T
                    # Treat one ulp of liquid as indistinguishable from full.
                    full = close + ice >= np.nextafter(ul, -np.inf)
                    peak[i] = max(peak[i], close[0] + ice[0] - ul[0])
                    interior[i] = max(interior[i], (close[1:] + ice[1:] - ul[1:]).max())
                    # Only a screen for possible perching. Require actual lateral loss
                    # at the boundary, and a non-full lower receiver at hour close.
                    active = full[1] and not full[2] and draw[1] > 0
                    totals[i] += [
                        k[0],
                        f[1],
                        f[0],
                        p[0],
                        draw[1] if active else 0,
                        float(active),
                        max(0, (close + ice - ul).max()),
                    ]
        for part in [-1, 0, 1, 2, 3]:
            mask = band == part if part >= 0 else np.ones(n, dtype=bool)
            v = totals[mask].mean(axis=0) * 1000
            opening = stock[days.index.get_loc(before), mask].mean()
            closing = stock[days.index.get_loc(end), mask].mean()
            row = {
                "run": label,
                "date": start,
                "band": "all" if part < 0 else str(20 * part),
                "sept": stock[days.index.get_loc(sept), mask].mean(),
                "opening": opening,
                "closing": closing,
                "intake": v[0],
                "returned": v[1],
                "gross_side": v[2],
                "basal": v[3],
                "wet_side_200": v[4],
                "wet_hours_200": v[5] / 1000,
                "excess_mm_h": v[6],
                "peak_top_excess_mm": peak[mask].max() * 1000,
                "peak_interior_excess_mm": interior[mask].max() * 1000,
            }
            if part < 0:
                week = days.loc[begin : begin + pd.Timedelta(days=6)]
                row.update(
                    prior_lateral=prior.lateral.sum(),
                    prior_surface=prior.surface.sum(),
                    prior_et=prior.et.sum(),
                    liquid=storm.liquid.sum(),
                    lateral=storm.lateral.sum(),
                    surface=storm.surface.sum(),
                    et=storm.et.sum(),
                    week_surface=week.surface.sum(),
                    week_lateral=week.lateral.sum(),
                    other_change=storm.liquid.sum()
                    - storm.lateral.sum()
                    - storm.surface.sum()
                    - storm.et.sum()
                    - v[3]
                    - (closing - opening),
                )
            result.append(row)
    return result


if __name__ == "__main__":
    work = Path(sys.argv[1])
    cases = [j for j in jobs() if j[3] == "D" and not j[-1]]
    cases.extend(
        (b, 0.5, 8, "D", n, False)
        for b in ["blackwood", "cedar"]
        for n in [40, 80, 160]
    )
    with ProcessPoolExecutor(6) as pool:
        rows = [
            r for batch in pool.map(profile, [(work, j) for j in cases]) for r in batch
        ]
    pd.DataFrame(rows).to_csv(work / "profile.csv", index=False, float_format="%.12g")
