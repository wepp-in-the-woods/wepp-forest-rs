"""Check full hill histories, recover area-weighted stocks and match recharge."""

import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from histories import here, ref, sha, x

s13 = here.parents[1] / "20261223_blackwood_snow"
sys.path.insert(0, str(s13 / "spatial"))
from stocks import AREA, HISTORY, INDEX

water = [
    "P",
    "RM",
    "SoilWaterTotal",
    "Snow-Water",
    "Ep",
    "Es",
    "Er",
    "ProfilePorosityCap",
    "ProfileFCStore",
    "ProfileWPStore",
    "frozwt",
]
toe = ["surface_m3", "lateral_m3", "bottom_drainage_m3", "sediment_kg"]
pat = r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)"


def load(d, i, dates, trace=True, *, record_ice=False):
    rec = {"hill": i, "days": len(dates), "hbp": sha(d / "pass.hbp")}
    assert rec["hbp"] == (d / "ok").read_text().strip()
    records = re.findall(pat, (d / "log").read_text())
    assert sorted(k for k, *_ in records) == [
        "hill",
        "lateral",
        "link",
        "soil",
        "surface",
    ]
    for k, n, drift, peak, bound in records:
        assert int(n) == len(dates) and abs(float(peak)) <= float(bound)
        rec[k + "_max_m3"] = abs(float(peak))
        rec[k + "_drift_m3"] = float(drift)
    wall, u, s, rss = map(float, (d / "time").read_text().split(","))
    rec.update(wall_s=wall, cpu_s=u + s, max_KiB=int(rss))
    home = d / "output/interchange"
    t = pq.read_table(home / f"H{i}.recharge.parquet", use_threads=False)
    assert (t["hillslope_id"].to_numpy() == i).all()
    np.testing.assert_array_equal(
        t["date"].to_numpy(), dates.to_numpy(dtype="datetime64[D]")
    )
    assert not t["tile_m3"].to_numpy().any()
    f = pd.DataFrame({k: t[k].to_numpy() for k in toe}, index=dates)
    bins = t["class_kg"].combine_chunks().values.to_numpy().reshape(len(f), 5)
    assert (
        np.isfinite(bins).all()
        and bins.min() >= 0
        and np.isfinite(f).all().all()
        and f.min().min() >= 0
    )
    np.testing.assert_allclose(bins.sum(axis=1), f.sediment_kg, rtol=1e-12, atol=1e-10)
    path = home / "H.wat.parquet"
    q = pq.read_table(
        path, columns=["year", "julian", "ofe_id", "Area", *water], use_threads=False
    )
    w = {k: q[k].to_numpy().reshape(len(dates), -1) for k in q.column_names}
    area = w["Area"][0].astype(float)
    n = len(area)
    assert (area > 0).all() and (w["Area"] == area).all()
    np.testing.assert_allclose(
        area, AREA.loc[AREA.hill == i, "area_m2"], atol=0.1, rtol=0
    )
    assert (w["year"] == dates.year.to_numpy()[:, None]).all()
    assert (w["julian"] == dates.day_of_year.to_numpy()[:, None]).all()
    assert (w["ofe_id"] == np.arange(1, n + 1)).all()
    rec.update(area_m2=area.sum(), ofes=n)
    for k in water:
        assert np.isfinite(w[k]).all(), (d, k)
        if k == "frozwt" and record_ice:
            # Retain every violation in the forensic analysis. The default
            # strict replay still fails on any negative stock.
            rec["negative_ice_count"] = int((w[k] < 0).sum())
            rec["minimum_ice_mm"] = w[k].min()
            for r, c in zip(*np.where(w[k] < 0), strict=True):
                print("NEGATIVE ICE", i, c + 1, dates[r], w[k][r, c], flush=True)
        elif k in ("Ep", "Es", "Er"):
            # EVAPPM can return negative potential ET. Keep every exception
            # visible and reconcile against the original historical records.
            rec[k + "_negative"] = int((w[k] < 0).sum())
            rec[k + "_min_mm"] = w[k].min()
            rec[k + "_negative_m3"] = (np.minimum(w[k], 0) * area).sum() / 1000
        else:
            assert w[k].min() >= 0, (d, k, w[k].min())
        f[k] = (w[k] * area).sum(axis=1)
    depth = np.zeros((len(dates), n))
    if trace:
        a = pd.read_csv(
            d / "obs", header=None, usecols=range(1, 14), float_precision="round_trip"
        ).to_numpy()
        (
            y,
            j,
            o,
            z,
            pending,
            omitted,
            _liquid,
            snow,
            rain,
            release,
            mass,
            heat,
            hours,
        ) = a.T
        r = (
            np.flatnonzero(dates.day_of_year == 1)[y.astype(int) - dates[0].year]
            + j.astype(int)
            - 1
        )
        c = o.astype(int) - 1
        assert (np.diff(r * n + c) > 0).all() and (dates.day_of_year[r] == j).all()
        assert np.isfinite(a).all() and (z >= 0).all()
        depth[r, c] = z
        rec.update(hours=int(hours.sum()), max_mass_m=mass.max(), max_heat_m=heat.max())
        for k, v in {
            "depth_m": z,
            "snow_mm": snow * 1000,
            "pack_rain_mm": rain * 1000,
            "pack_release_mm": release * 1000,
            "omitted_mm": omitted * 1000,
            "pending_mm": pending * 1000,
        }.items():
            f[k] = np.bincount(r, weights=v * area[c], minlength=len(dates))
    return rec, f, w["Snow-Water"], depth


def read(task):
    case, i, record_ice = task
    d = x / case / str(i)
    rec, f, swe, depth = load(d, i, HISTORY, case != "F", record_ice=record_ice)
    if case == "A":
        assert rec["hbp"] == sha(ref / f"output/H{i}.hbp"), i
    if case == "F":
        assert sha(d / "output/interchange/H.wat.parquet") == sha(
            x / "C" / str(i) / "output/interchange/H.wat.parquet"
        )
    target = ref if case == "A" else x / "network" / case
    file = f"interchange/H{i}.recharge.parquet"
    p, q = [
        pq.read_table(base / "output" / file, use_threads=False) for base in [target, d]
    ]
    for key in toe:
        np.testing.assert_allclose(
            p[key].to_numpy(), q[key].to_numpy(), rtol=1e-12, atol=1e-10
        )
    np.testing.assert_allclose(
        p["class_kg"].combine_chunks().values.to_numpy(),
        q["class_kg"].combine_chunks().values.to_numpy(),
        rtol=1e-12,
        atol=1e-10,
    )
    rec.update({k: f[k].sum() for k in toe})
    return rec, f, swe[INDEX], depth[INDEX]


def aggregate(case, record_ice):
    folder = ref if case == "A" else x / "network" / case
    network = folder / ("f100" if case == "A" else "main") / "output/interchange"
    topo = np.loadtxt(folder / "runs/pw0.str", skiprows=1, dtype=int)
    receiver = {h: i for i, ids in enumerate(topo[:, 1:4]) for h in ids if h > 0}
    assert len(receiver) == np.count_nonzero(topo[:, 1:4]) == 601 and len(topo) == 315
    recharge = np.zeros((len(HISTORY), 315))
    records = []
    stocks = []
    depths = []
    total = None
    with ProcessPoolExecutor(6) as pool:
        for rec, f, swe, z in pool.map(
            read, [(case, i, record_ice) for i in range(1, 602)]
        ):
            hill = rec["hill"]
            recharge[:, receiver[hill]] += f.bottom_drainage_m3.to_numpy()
            total = f if total is None else total + f
            records.append(rec)
            stocks.append(swe)
            depths.append(z)
            if hill in [381, 591, 549, 581, 149, 195, 210, 417]:
                f.to_parquet(x / f"{case}{hill}.parquet")
    projected = (
        pq.read_table(
            network / "reach_groundwater.parquet", columns=["hill_recharge_m3"]
        )[0]
        .to_numpy()
        .reshape(recharge.shape)
    )
    np.testing.assert_allclose(projected, recharge, rtol=0, atol=1e-9)
    daily = pd.read_csv(x / f"{case}.daily.csv", index_col="date", parse_dates=True)
    assert daily.index.equals(HISTORY)
    np.testing.assert_allclose(daily.hills_kg, total.sediment_kg, rtol=1e-12, atol=1e-9)
    np.testing.assert_allclose(
        daily.hill_recharge_m3, total.bottom_drainage_m3, rtol=1e-12, atol=1e-9
    )
    ledger = pd.DataFrame(records)
    assert ledger.ofes.sum() == 2335
    area = ledger.area_m2.sum()
    print(
        case,
        area,
        abs(projected - recharge).max(),
        abs(daily.hills_kg - total.sediment_kg).max(),
    )
    for k in total:
        if k not in toe:
            total[k] /= area
    total["et"] = total.Ep + total.Es + total.Er
    total.to_parquet(x / f"{case}.hills.parquet")
    ledger.to_csv(x / f"{case}.ledger.csv", index=False)
    np.savez(x / case / "survey.npz", swe=np.hstack(stocks), depth=np.hstack(depths))


if __name__ == "__main__":
    assert __debug__
    record_ice = sys.argv[1] == "--record-negative-ice"
    for name in sys.argv[2 if record_ice else 1 :]:
        aggregate(name, record_ice)
