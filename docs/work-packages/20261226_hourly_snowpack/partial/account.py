"""Check model cells and daily stocks against independent mm intersections."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from panel import ARMS, IDS, SOURCE, original

WAT = [
    "Area",
    "ProfileDepth",
    "ProfilePorosityCap",
    "ProfileFCStore",
    "ProfileWPStore",
    "SoilWaterTotal",
    "frozwt",
    "Ep",
    "Es",
    "Er",
    "year",
    "month",
    "OFE",
]


def verify(home, i, arm):
    lines = (home / f"runs/p{i}.sol").read_text()
    keys = [
        Path(s).name.split("-")[0]
        for s in lines.splitlines()
        if "/soils/" in s and s.endswith(".sol")
    ]
    sol = iter(lines.split("Any comments:")[1].strip().splitlines())
    assert next(sol).split() == [str(len(keys)), "1"]
    trace = iter(
        [
            list(map(float, s.split(",")[1:]))
            for s in (home / f"{i}.err").read_text().splitlines()
            if s.startswith("CELL,")
        ]
    )
    values = []
    for o, key in enumerate(keys):
        header = next(sol).split("'")[4].split()
        saturation = float(header[2])
        data = np.array([next(sol).split() for j in range(int(header[0]))], float)
        next(sol)
        depth = min(int(SOURCE[key][-1]["hzdepb_r"]) * 10, 1800)
        assert min(data[-1, 0], 1800) == depth
        tops = np.r_[0, data[:-1, 0]]
        data[:, 1] = data[:, 1].clip(0.8, 2)
        data[:, 8] = data[:, 8].clip(max=10)
        data[:, 10] = data[:, 10].clip(max=85)
        accum = np.zeros(4)
        for z in range(0, depth, 200):
            dz = min(depth - z, 200)
            overlap = (np.minimum(z + dz, data[:, 0]) - np.maximum(z, tops)).clip(min=0)
            assert overlap.sum() == dz
            weight = overlap / dz
            _, bd, _, _, fc, wp, sand, clay, om, cec, rock = weight @ data
            sand, clay, om, rock = np.array([sand, clay, om, rock]) / 100
            width = dz / 1000 if z else 0.1
            act = (
                np.clip((cec - om * (142 + 170 * width)) / (100 * clay), 0.15, 0.65)
                if clay
                else 0.15
            )
            air = (
                3.8
                + 1.9 * clay**2
                - 3.365 * sand
                + 12.6 * act * clay
                + 100 * om * (sand / 2) ** 2
            ) / 100
            por = (1 - bd / 2.65) * (1 - air)
            fine = (1 - rock) / bd
            cpm = fine / (fine + rock / 2.65)
            if arm == "partial":
                factor = min(cpm, 0.83 * por / fc)
                fc, wp = max(0.01, fc * factor), max(0.01, wp * factor)
            else:
                # Integrate the original survey, independent of the staged deck.
                y = np.zeros(2)
                top = 0
                for h in SOURCE[key]:
                    bottom = int(h["hzdepb_r"]) * 10
                    f = max(0, min(bottom, z + dz) - max(z, top)) / dz
                    pair = (
                        [float(h[k]) / 100 for k in ("wthirdbar_r", "wfifteenbar_r")]
                        if h["wthirdbar_r"]
                        else [float(h[k]) for k in ("fc_recovered", "wp_recovered")]
                    )
                    y += f * np.array(pair)
                    top = bottom
                np.testing.assert_allclose([fc, wp], y, atol=1e-10, rtol=0)
            v = cpm if arm == "pores" else 1
            limit = por * v
            saturation = max(saturation, wp / (por * cpm))
            initial = saturation * por * cpm
            ks = 1 / (weight @ (1 / data[:, 2]))
            lat = weight @ (data[:, 2] * data[:, 3])
            idx, c, thick, k, lateral, tf, tw, cap, ratio, stock, ul, threshold, hk = (
                next(trace)
            )
            assert (idx, c) == (o, z // 200)
            np.testing.assert_allclose(
                [k * 3.6e6, lateral * 3.6e6], [ks, lat], rtol=5e-6
            )
            np.testing.assert_allclose(
                [thick, tf, tw, cap, ratio, stock, ul, threshold],
                [
                    width,
                    fc,
                    wp,
                    limit,
                    cpm,
                    (initial - wp) * width,
                    (limit - wp) * width,
                    (fc - wp + air * v) * width,
                ],
                rtol=0,
                atol=2e-6,
            )
            assert 0 < tw < tf < cap and 0 <= stock <= ul and threshold < ul and hk > 0
            accum += dz * np.array([limit, fc, wp, initial])
        values.append([depth, *accum])
    assert next(trace, None) is None
    return np.asarray(values)


def account(archive, work, out):
    rows = []
    for basin, ids in IDS.items():
        for mode in "DS":
            for arm in ["active", "listed", *ARMS]:
                home = work / basin / f"{mode}-{arm}"
                if arm == "active":
                    home = original(archive, basin, mode)
                elif arm == "listed":
                    home = archive / "storage" / basin / f"{mode}-listed"
                parts = []
                for i in ids:
                    p = home / f"hills/{i}/interchange/H.wat.parquet"
                    t = pq.ParquetFile(p).read(columns=WAT, use_threads=False)
                    n = int(t.column("OFE").to_numpy().max())
                    a, depth, cap, fc, wp, total, ice, ep, es, er, year, month, idx = [
                        c.to_numpy().reshape(-1, n) for c in t.columns
                    ]
                    assert (idx == np.arange(1, n + 1)).all()
                    initial = np.full(n, np.nan)
                    if arm in ARMS:
                        expected = verify(home, i, arm)
                        for col, series in enumerate([depth, cap, fc, wp]):
                            assert abs(series - expected[:, col]).max() < 0.001
                        initial = expected[:, 4]
                    # The archived pore diagnostic includes tillage. Compare the
                    # static candidate bound only to candidate daily stocks.
                    valid = (year[:, 0] >= (1995 if basin == "cedar" else 1982)) & (
                        year[:, 0] <= (2002 if basin == "cedar" else 2025)
                    )
                    summer = valid & (month[:, 0] >= 7) & (month[:, 0] <= 9)
                    years = len(np.unique(year[valid, 0]))
                    diff = total - cap
                    part = pd.DataFrame(
                        {
                            "area": a[0],
                            "depth": depth[0],
                            "cap": cap[0],
                            "fc": fc[0],
                            "wp": wp[0],
                            "initial": initial,
                            "plant": ep[valid].sum(axis=0) / years,
                            "summer_plant": ep[summer].sum(axis=0) / years,
                            "soil_evap": es[valid].sum(axis=0) / years,
                            "interception_evap": er[valid].sum(axis=0) / years,
                            "excess": diff.max(axis=0),
                            "dry_gap": (wp - total).max(axis=0),
                            "ice": ice.max(axis=0),
                        }
                    )
                    parts.append(part)
                table = pd.concat(parts)
                averages = (
                    table.drop(columns=["area", "excess", "dry_gap", "ice"])
                    .multiply(table.area, axis=0)
                    .sum(min_count=1)
                    / table.area.sum()
                )
                rows.append(
                    dict(
                        basin=basin,
                        mode=mode,
                        arm=arm,
                        **averages.to_dict(),
                        max_excess=table.excess.max(),
                        max_dry_gap=table.dry_gap.max(),
                        max_ice=table.ice.max(),
                    )
                )
    pd.DataFrame(rows).to_csv(out / "account.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    account(*map(Path, sys.argv[1:]))
