"""Full-basin daily delivery, event storm timing and storage at each OFE."""

import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rain"))
from ledger import DATES, read

DATES_OF_INTEREST = {1994: "1994-10-27", 1999: "1999-11-25"}
AREA = 19258143.32


def soil(file):
    notes, body = file.read_text().split("Any comments:")
    names = re.findall(r"/soils/([^/\n]+)\.sol", notes)
    rows = body.strip().splitlines()
    count, flag = map(int, rows.pop(0).split())
    assert len(names) == count and flag == 1
    for name in names:
        n = int(rows.pop(0).split("'")[4].split()[0])
        layers = [list(map(float, z.split())) for z in rows[:n]]
        bed = float(rows[n].split()[-1])
        rows = rows[n + 1 :]
        yield {
            "source_file": name,
            "map_unit": name.split("-")[0],
            "depth": layers[-1][0],
            "top_ks": layers[0][2],
            "bed_ks": bed,
        }
    assert not rows


def unpack(job):
    case, i = job
    path = case / f"hills/{i}/interchange"
    w = read(
        path / "H.wat.parquet",
        [
            "OFE",
            "Area",
            "Ep",
            "SoilWaterTotal",
            "ProfileDepth",
            "ProfilePorosityCap",
            "ProfileFCStore",
            "ProfileWPStore",
            "P",
            "RM",
            "Snow-Water",
            "frozwt",
        ],
    )
    p = read(path / "H.pass.parquet", ["runvol", "sbrunv", "gwbfv"])
    soils = list(soil(case / f"runs/p{i}.sol"))
    area = w["Area"][0]
    assert (w["Area"] == area).all() and (
        w["OFE"] == np.arange(1, len(soils) + 1)
    ).all()
    climate = (case / f"runs/p{i}.cli").read_text().splitlines()[15:]
    out = []
    for year, date in DATES_OF_INTEREST.items():
        j = DATES.get_loc(date)
        day, month, y, precip, dur, _tp, ip, *_ = map(float, climate[j].split())
        assert (day, month, y) == (DATES[j].day, DATES[j].month, year)
        for k, s in enumerate(soils):
            out.append(
                dict(
                    hill=i,
                    ofe=k + 1,
                    year=year,
                    area=area[k],
                    **s,
                    profile=w["ProfileDepth"][j, k],
                    por=w["ProfilePorosityCap"][j, k],
                    field=w["ProfileFCStore"][j, k],
                    wp=w["ProfileWPStore"][j, k],
                    soil0=w["SoilWaterTotal"][j - 1, k],
                    change=w["SoilWaterTotal"][j, k] - w["SoilWaterTotal"][j - 1, k],
                    swe0=w["Snow-Water"][j - 1, k],
                    ice0=w["frozwt"][j - 1, k],
                    ep=w["Ep"][j, k],
                    liquid=w["RM"][j, k],
                    p=w["P"][j, k],
                    cli=precip,
                    duration_h=dur,
                    ip=ip,
                    **{
                        col: p[c][j, 0] * 1000 / area.sum()
                        for col, c in [
                            ("surface", "runvol"),
                            ("lateral", "sbrunv"),
                            ("base", "gwbfv"),
                        ]
                    },
                )
            )
    return out


def save(out, name, rows):
    pd.DataFrame(rows).to_csv(out / (name + ".csv"), index=False, float_format="%.10g")


def mean(t):
    return t.select_dtypes("number").multiply(t.area, axis=0).sum() / t.area.sum()


def extract(archive, work, workers):
    with ProcessPoolExecutor(workers) as pool:
        t = pd.DataFrame(
            [
                r
                for a in pool.map(
                    unpack,
                    [(archive / "cedar/D-legacy", i) for i in range(1, 865)],
                    chunksize=8,
                )
                for r in a
            ]
        )
    assert len(t) == 3808
    t.to_parquet(work / "ofes.parquet")


def report(archive, work, out):
    t = pd.read_parquet(work / "ofes.parquet")
    obs = pd.read_csv(HERE.parent / "n5/cedar.csv", index_col="date", parse_dates=True)
    rows = []
    route = []
    for case in ["D-legacy", "S-legacy", "D-both", "S-both"]:
        x = pd.read_parquet(archive / "cedar" / case / "all.parquet")
        x["delta_soil"] = x.soil.diff()
        x["delta_swe"] = x.swe.diff()
        x["delta_reach"] = x.reach.diff()
        x["outlet_mm"] = x.q * 86400 * 1000 / AREA
        x["route_error"] = x.delivery + x.exchange - x.delta_reach - x.outlet_mm
        x["observed"] = obs.obs
        x["estimated"] = obs.estimated
        for year, date in DATES_OF_INTEREST.items():
            d = pd.Timestamp(date)
            b = x.loc[d - pd.Timedelta(days=3) : d + pd.Timedelta(days=3)]
            for day, a in b.iterrows():
                route.append(
                    dict(
                        model=case,
                        date=day.date(),
                        **a[
                            [
                                "observed",
                                "estimated",
                                "q",
                                "precip",
                                "liquid",
                                "delta_swe",
                                "delta_soil",
                                "et",
                                "deep",
                                "surface",
                                "lateral",
                                "base",
                                "delivery",
                                "exchange",
                                "delta_reach",
                                "outlet_mm",
                                "route_error",
                            ]
                        ].to_dict(),
                    )
                )
            if case != "D-legacy":
                continue
            f = t[t.year == year].copy()
            np.testing.assert_allclose(f.area.sum(), AREA, atol=1e-4, rtol=0)
            for k in ["surface", "lateral", "base", "liquid"]:
                np.testing.assert_allclose(mean(f)[k], x.loc[d, k], rtol=1e-7)
            f["extended_pct"] = (f.profile - f.depth > 1) * 100
            f["top100_pct"] = (f.top_ks == 100) * 100
            f["added_depth"] = f.profile - f.depth
            f["room"] = f.por - f.soil0
            for tag, g in [("all", f), *f.groupby("map_unit")]:
                m = mean(g)
                rows.append(
                    dict(
                        year=year,
                        map_unit=tag,
                        ofes=len(g),
                        area_pct=g.area.sum() * 100 / AREA,
                        **m.drop(["area", "hill", "ofe", "year"]).to_dict(),
                    )
                )
    save(out, "profiles", rows)
    save(out, "delivery", route)


if __name__ == "__main__":
    archive, work, out = map(Path, sys.argv[1:4])
    extract(archive, work, int(sys.argv[4]))
    report(archive, work, out)
