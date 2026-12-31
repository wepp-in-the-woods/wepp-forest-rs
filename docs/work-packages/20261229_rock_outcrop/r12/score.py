"""Audit routed histories from the actual R11 reader and retain the R4 event definitions."""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from hills import HERE, R4
from winter_arrivals import arrivals

sys.path.insert(0, str(HERE.parent / "r4"))
import analyze
from observations import MM, daily_scores, fit, flood_scores, observations

x = Path(os.environ["X"])
days = pd.date_range("1980-01-01", "2003-12-31")
columns = ["surface_m3", "lateral_m3", "tile_m3", "bottom_drainage_m3", "sediment_kg"]
cases = ["A", "B", "M", "D0", "F", "E", "C", "Z"]


def emit(frame, file):
    analyze.save(frame, x / file)


def hill_totals(a, path):
    # Do not credit lateral exchange again as streamflow at intermediate OFEs.
    topo = np.loadtxt(path / "runs/pw0.str", skiprows=1, dtype=int)
    receiver = {h: i for i, ids in enumerate(topo[:, 1:4]) for h in ids if h > 0}
    assert len(receiver) == np.count_nonzero(topo[:, 1:4]) == 864
    assert len(topo) == 371
    reach = np.zeros((8766, 371))
    daily = np.zeros((8766, 5))
    stock = np.zeros((8766, 5))
    classes = 0.0
    rows = []
    for i in range(1, 865):
        key = f"H{i}.recharge.parquet"
        p = path / "output/interchange" / key
        t = pq.read_table(p, use_threads=False)
        np.testing.assert_array_equal(
            t["date"].to_numpy(), days.to_numpy(dtype="datetime64[D]")
        )
        assert (t["hillslope_id"].to_numpy() == i).all()
        v = np.column_stack([t[k].to_numpy() for k in columns])
        assert np.isfinite(v).all() and v.min() >= 0 and not v[:, 2].any()
        bins = t["class_kg"].combine_chunks().values.to_numpy().reshape(-1, 5)
        assert bins.min() >= 0
        classes = max(classes, np.abs(bins.sum(axis=1) - v[:, 4]).max())
        np.testing.assert_allclose(bins.sum(axis=1), v[:, 4], rtol=1e-12, atol=1e-10)
        reach[:, receiver[i]] += v[:, 3]
        daily += v
        rows.append(dict(model=a, hill=i, **dict(zip(columns, v.sum(axis=0)))))
        if a in ("E", "C", "F", "Z"):
            orig = x / a / str(i) / "output/interchange"
            hill = pq.read_table(orig / key, use_threads=False)
            for col in columns:
                np.testing.assert_allclose(
                    hill[col].to_numpy(), t[col].to_numpy(), rtol=1e-12, atol=1e-10
                )
            np.testing.assert_allclose(
                bins,
                hill["class_kg"].combine_chunks().values.to_numpy().reshape(-1, 5),
                rtol=1e-12,
                atol=1e-10,
            )
            keys = [
                "P",
                "Ep",
                "Es",
                "Er",
                "SoilWaterTotal",
                "Snow-Water",
                "ProfilePorosityCap",
            ]
            w = pq.read_table(
                orig / "H.wat.parquet",
                columns=["year", "julian", "Area", "ofe_id", *keys],
                use_threads=False,
            )
            n = len(w) // len(days)
            assert n == len(
                json.loads((x / a / str(i) / f"p{i}.soil.yaml").read_bytes())["ofes"]
            )
            for k, z in [
                ("year", days.year),
                ("julian", days.dayofyear),
                ("ofe_id", range(1, n + 1)),
            ]:
                np.testing.assert_array_equal(
                    w[k].to_numpy(),
                    np.tile(z, len(days)) if k == "ofe_id" else np.repeat(z, n),
                )

            assert w["Area"].to_numpy().min() > 0
            for field in keys:
                values = w[field].to_numpy()
                assert np.isfinite(values).all() and values.min() >= 0, (
                    a,
                    i,
                    field,
                    values.min(),
                )

            def average(k, w=w, n=n):
                return (
                    (w[k].to_numpy() * w["Area"].to_numpy())
                    .reshape(len(days), n)
                    .sum(axis=1)
                    * MM
                    / 1000
                )

            rain, ep, es, er, soil, snow, pore = map(average, keys)
            stock += np.column_stack([rain, ep + es + er, soil, snow, pore])
    emit(pd.DataFrame(rows), f"{a}.hills.csv")
    return daily, reach, stock, classes


def audit(a):
    base = x / "network" / a
    out = base / "main/output"
    assert (base / "main/verified.json").exists()
    d, stats, _ = analyze.check(out, base / "runs", "Map", a, 1.0, "2003-12-31")
    stats.update(analyze.source_budget(base / "main/stderr", d))
    assert d.index.equals(days) and not d.mass_without_water.any()
    assert d.deep_seepage_m3.eq(0).all()
    assert (
        (
            d[
                [
                    "q",
                    "peak",
                    "outlet_kg",
                    "bed_kg",
                    "closing_suspended_kg",
                    "hills_kg",
                    "detached_kg",
                    "released_kg",
                    "deposited_kg",
                ]
            ]
            >= 0
        )
        .all()
        .all()
    )
    daily, reach, stock, classes = hill_totals(a, base)
    projected = (
        pq.read_table(
            out / "interchange/reach_groundwater.parquet", columns=["hill_recharge_m3"]
        )[0]
        .to_numpy()
        .reshape(len(d), 371)
    )
    np.testing.assert_allclose(projected, reach, rtol=0, atol=1e-9)
    np.testing.assert_allclose(d.hills_kg, daily[:, 4], rtol=1e-12, atol=1e-9)
    np.testing.assert_allclose(d.hill_recharge_m3, daily[:, 3], rtol=1e-12, atol=1e-9)
    stats.update(
        model=a,
        max_projection_error_kg=classes,
        max_recharge_error_m3=abs(projected - reach).max(),
        max_sed_input_error_kg=abs(d.hills_kg - daily[:, 4]).max(),
    )
    for c in columns:
        d["toe_" + c] = daily[:, columns.index(c)]
    if a in ("C", "E", "F", "Z"):
        d[["weather", "et", "storage", "swe", "pore"]] = stock
    d.to_pickle(base / "flow.pkl")
    emit(pd.DataFrame([stats]), f"{a}.audit.csv")
    print(a, stats["max_basin_m3"], stats["max_network_error_kg"], flush=True)


def score():
    obs, events = observations()
    flows = []
    floods = []
    scores = []
    annual = []
    sediment = []
    episodes = []
    weeks = []
    daily = obs[["obs", "estimated", "use", "wepp_260430"]].copy()
    previous = pd.read_csv(R4 / "annual.csv").set_index(["model", "year"])
    histories = {a: pd.read_pickle(x / "network" / a / "flow.pkl") for a in cases}
    cut = histories["A"].loc["1982":].outlet_kg.quantile(0.99) / 1000
    for a, d in histories.items():
        daily[a] = d.q
        daily[a + "_t"] = d.outlet_kg / 1000
        y = d.loc["1982":]
        s, r = analyze.sediment(a, y.outlet_kg / 1000, cut)
        sediment.append(s)
        episodes.append(r)
        for year, g in y.groupby(y.index.year):
            data = {
                "model": a,
                "year": year,
                "surface": g.toe_surface_m3.sum() * MM,
                "lateral": g.toe_lateral_m3.sum() * MM,
                "recharge": g.toe_bottom_drainage_m3.sum() * MM,
            }
            data["mean_gw"] = g.closing_shallow_m3.mean() * MM
            data["gw_change"] = (
                sum(
                    g[f"closing_{k}_m3"].iloc[-1] - g[f"opening_{k}_m3"].iloc[0]
                    for k in ["shallow", "spill"]
                )
                * MM
            )
            for k in ("spring", "gauge", "channel_recharge", "spill_admitted"):
                data[k] = g[k + "_m3"].sum() * MM
            for k in (
                "hills",
                "detached",
                "deposited",
                "released",
                "outlet",
                "bed_change",
            ):
                data[k + "_t"] = g[k + "_kg"].sum() / 1000
            if a in ("E", "C", "F", "Z"):
                data.update(
                    et=g.et.sum(),
                    september=g.at[pd.Timestamp(year, 9, 30), "storage"],
                    november=g.at[pd.Timestamp(year, 11, 30), "storage"],
                    mean_swe=g.swe.mean(),
                    capacity=g.pore.mean(),
                )
            else:
                prev = previous.loc[a, year]
                for k in ("gauge", "outlet_t", "hills_t"):
                    np.testing.assert_allclose(data[k], prev[k], rtol=1e-10)
                for k in ("et", "september", "november", "mean_swe"):
                    data[k] = prev[k]
            annual.append(data)
    for a in ["wepp_260430", *cases]:
        f = fit(obs, events, a, daily[a])
        flows_, w = daily_scores(a, daily[a], obs)
        flows.extend(flows_)
        weeks.append(w)
        scores.extend(flood_scores(a, f))
        floods.append(f.reset_index())

    emit(
        arrivals(x, days, MM, histories["C"].weather, histories["E"].weather),
        "timing.csv",
    )
    np.testing.assert_array_equal(histories["C"].weather, histories["Z"].weather)
    for k in [
        "q",
        "weather",
        "peak",
        "hill_recharge_m3",
        "toe_surface_m3",
        "toe_lateral_m3",
        "storage",
        "swe",
        "et",
        "gauge_m3",
    ]:
        np.testing.assert_array_equal(histories["E"][k], histories["F"][k])
    for key, data in {
        "flow": pd.DataFrame(flows),
        "annual": pd.DataFrame(annual),
        "events": pd.concat(floods),
        "scores": pd.DataFrame(scores),
        "sediment": pd.DataFrame(sediment),
        "episodes": pd.concat(episodes),
        "low": pd.concat(weeks),
        "audit": pd.concat([pd.read_csv(x / f"{a}.audit.csv") for a in cases]),
    }.items():
        emit(data, key + ".csv")
    emit(daily.rename_axis("date").reset_index(), "outlet.csv.gz")


if __name__ == "__main__":
    for arm in sys.argv[1:]:
        if arm == "score":
            score()
        else:
            audit(arm)
