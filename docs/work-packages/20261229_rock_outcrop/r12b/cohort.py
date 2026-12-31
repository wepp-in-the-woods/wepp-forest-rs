"""Compare U with the mapped reference from hill inputs through terminal fluxes."""

import json
import math
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "r12"))
from hills import sha
from score import MM, days, observations

x, old, mapped = [Path(os.environ[k]) for k in ("X", "PREV", "MAP")]
cases = {"C": old, "U": x, "H": mapped}
out = here / "results"
evaluated = days.year >= 1982
years = len(set(days.year[evaluated]))
hours = evaluated.sum() * 24 / years


def save(data, name):
    data.to_csv(
        out / name,
        index=False,
        float_format="%.12g",
        compression={"method": "gzip", "mtime": 0} if name.endswith(".gz") else None,
    )


def decks():
    tab = pd.read_csv(x / "decks.csv", converters={"U_mm_h": float, "H_mm_h": float})
    assert tab.U_mm_h.nunique() == 1 and len(tab) == 864 and tab.ofes.sum() == 1904
    assert np.array_equal(tab.hill, np.arange(1, 865))
    assert math.isclose(tab.area_m2.sum() * MM, 1000, rel_tol=1e-12)
    np.testing.assert_allclose(
        np.average(tab.H_mm_h, weights=tab.area_m2), tab.U_mm_h.iloc[0], rtol=1e-14
    )
    return tab


def verify(row):
    i = str(row.hill)
    h, u = [base / "C" / i for base in [mapped, x]]
    p = f"p{i}"
    for f in (
        p + ".cli",
        p + ".man",
        p + ".slp",
        "pmetpara.txt",
        "frost.txt",
        "run.toml",
    ):
        assert sha(h / f) == sha(u / f), (i, f)
    soil = p + ".soil.yaml"
    assert sha(h / soil) == row.H_sha256 and sha(u / soil) == row.U_sha256
    expected, actual = [json.loads((d / soil).read_bytes()) for d in (h, u)]
    rock = []
    for ofe in expected["ofes"]:
        b = ofe["mineral"]["bottom_boundary"]
        assert b["conductivity_mm_h"] == row.H_mm_h
        assert b["thickness_mm"] == 10000 and b["enabled"] == 1
        b["conductivity_mm_h"] = row.U_mm_h
        rock.append(ofe["rock_area_fraction"])
    assert expected == actual and len(rock) == row.ofes
    return np.array(rock)


def samples():
    _, events = observations()
    autumn = events[events.autumn]
    take = np.array([days.get_loc(d) for d in autumn.index])[:, None] + np.arange(-3, 4)
    assert take.shape == (23, 7)
    return take


def hill(row, ids):
    rock = verify(row)
    n = row.ofes
    i = row.hill
    result = {
        "hill": i,
        "area_m2": row.area_m2,
        "ofes": n,
        "H_mm_h": row.H_mm_h,
        "U_mm_h": row.U_mm_h,
    }
    data = {}
    changed = []
    for arm, base in cases.items():
        directory = base / "C" / str(i) / "output/interchange"
        t = pq.read_table(
            directory / f"H{i}.recharge.parquet",
            columns=["date", "surface_m3", "lateral_m3", "bottom_drainage_m3"],
            use_threads=False,
        )
        np.testing.assert_array_equal(
            t["date"].to_numpy(), days.to_numpy(dtype="datetime64[D]")
        )
        s, l, b = [t[k].to_numpy() * 1000 / row.area_m2 for k in t.column_names[1:]]
        w = pq.read_table(
            directory / "H.wat.parquet",
            columns=[
                "ofe_id",
                "year",
                "julian",
                "Area",
                "SoilWaterTotal",
                "P",
                "frozwt",
                "ProfilePorosityCap",
            ],
            use_threads=False,
        )

        def field(k, w=w):
            return w[k].to_numpy().reshape(len(days), n)

        np.testing.assert_array_equal(field("year").T, np.tile(days.year, (n, 1)))
        np.testing.assert_array_equal(
            field("julian").T, np.tile(days.day_of_year, (n, 1))
        )
        np.testing.assert_array_equal(
            field("ofe_id"), np.tile(np.arange(1, n + 1), (len(days), 1))
        )
        a = field("Area")[0]
        assert np.all(field("Area") == a)
        np.testing.assert_allclose(a.sum(), row.area_m2, rtol=1e-11)
        if arm == "U":
            prior_area = a
            p = field("P")
            pore = field("ProfilePorosityCap")
            ice = field("frozwt")
        if arm == "H":
            np.testing.assert_array_equal(a, prior_area)
            result["max_pore_delta_mm"] = abs(field("ProfilePorosityCap") - pore).max()
            diff = field("P") - p
            for d, j in np.argwhere(diff != 0):
                assert d > 0
                changed.append(
                    {
                        "hill": i,
                        "ofe": j + 1,
                        "date": days[d],
                        "area_m2": a[j],
                        "U": p[d, j],
                        "H": field("P")[d, j],
                        "U_ice": ice[d - 1, j],
                        "H_ice": field("frozwt")[d - 1, j],
                    }
                )
        stock = (field("SoilWaterTotal") * a).sum(axis=1) / row.area_m2
        result["mineral_m2"] = np.dot(a, 1 - rock)
        for name, values in [("surface", s), ("lateral", l), ("recharge", b)]:
            result[arm + "_" + name] = values[evaluated].sum() / years
        result[arm + "_sept"] = stock[
            evaluated & (days.month == 9) & (days.day == 30)
        ].mean()
        result[arm + "_nov"] = stock[
            evaluated & (days.month == 11) & (days.day == 30)
        ].mean()
        result[arm + "_autumn"] = (s + l)[ids].sum()
        data[arm] = np.stack(
            [
                stock[ids[:, 0] - 1],
                s[ids].sum(axis=1),
                l[ids].sum(axis=1),
                b[ids].sum(axis=1),
            ],
            axis=1,
        )
    return result, changed, data


def reduce(frame):
    result = []
    for name, grp in [
        ("lower", frame[frame.H_mm_h < frame.U_mm_h]),
        ("higher", frame[frame.H_mm_h > frame.U_mm_h]),
        ("all", frame),
    ]:
        a = grp.area_m2
        for field in ["surface", "lateral", "recharge", "sept", "nov", "autumn"]:
            c, u, h = [grp[f"{k}_{field}"] for k in cases]
            result.append(
                {
                    "group": name,
                    "variable": field,
                    "hills": len(grp),
                    "area_m2": a.sum(),
                    "C": np.average(c, weights=a),
                    "U": np.average(u, weights=a),
                    "H": np.average(h, weights=a),
                    "H_minus_U": np.average(h - u, weights=a),
                    "basin_delta": ((h - u) * a).sum() * MM / 1000,
                    "higher": (h > u).sum(),
                    "lower": (h < u).sum(),
                }
            )
    save(pd.DataFrame(result), "groups.csv")
    means = []
    for label, k in [
        ("C", np.full(len(frame), 0.10)),
        ("U", frame.U_mm_h),
        ("H", frame.H_mm_h),
    ]:
        a = frame.area_m2
        soil = frame.mineral_m2
        nominal = np.dot(k, soil) / a.sum() * hours
        realized = np.average(frame[label + "_recharge"], weights=a)
        means.append(
            {
                "model": label,
                "area_m2": a.sum(),
                "mineral_m2": soil.sum(),
                "total_mean": np.average(k, weights=a),
                "mineral_mean": np.average(k, weights=soil),
                "nominal_mm": nominal,
                "recharge_mm": realized,
                "difference_mm": realized - nominal,
            }
        )
    save(pd.DataFrame(means), "weights.csv")


def main():
    ids = samples()
    with ThreadPoolExecutor(max_workers=5) as pool:
        items = list(pool.map(lambda r: hill(r, ids), decks().itertuples(index=False)))
    frame = pd.DataFrame([r[0] for r in items])
    save(frame, "hills.csv")
    changes = pd.DataFrame([v for r in items for v in r[1]])
    save(changes, "arrivals.csv")
    reduce(frame)
    grouped = []
    mask = (frame.H_mm_h < frame.U_mm_h).to_numpy()
    for name, idx in [("lower", mask), ("higher", ~mask)]:
        for arm in cases:
            w = frame.area_m2.to_numpy()[idx]
            vals = np.array([r[2][arm] for r in items])[idx]
            # Each group's contribution is expressed over Cedar's entire area.
            df = pd.DataFrame(
                (w[:, None, None] * vals).sum(axis=0) * MM / 1000,
                columns=["opening", "surface", "lateral", "recharge"],
            )
            grouped.append(df.assign(model=arm, group=name, date=days[ids[:, 3]]))
    save(pd.concat(grouped), "contributors.csv")
    (out / "decks.csv").write_bytes((x / "decks.csv").read_bytes())


if __name__ == "__main__":
    assert __debug__
    main()
