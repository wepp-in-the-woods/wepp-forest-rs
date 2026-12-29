"""Reduce the complete experimental runs, including checks outside the fit dates."""

import json
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "calibration"))
from baseline import audit, summarize
from metrics import main as metrics
from routes import (
    DATES,
    HERE,
    WATER,
    gauge,
    readgrid,
    recession,
    save,
    score,
    sha,
    water,
)


def check_sources(root):
    lines = (root / "local0/runs/pw0.str").read_text().splitlines()[1:]
    seen = []
    supply = np.zeros((len(DATES), 315))
    for j, line in enumerate(lines):
        for i in map(int, line.split()[1:4]):
            if i:
                seen.append(i)
                source = pq.read_table(
                    root / f"output/interchange/H{i}.recharge.parquet",
                    columns=["bottom_drainage_m3"],
                )[0].to_numpy()
                assert (source >= 0).all() and np.isfinite(source).all()
                supply[:, j] += source
    assert sorted(seen) == list(range(1, 602))
    return supply


def ledger(folder, frac, gw, supply, turnover_days=10.0):
    reach = pd.read_parquet(folder / "reach_groundwater.parquet")
    assert pd.DatetimeIndex(reach.date).equals(DATES.repeat(315))
    np.testing.assert_array_equal(
        reach.reach_id, np.tile(np.arange(1, 316), len(DATES))
    )

    def q(k):
        return reach[k + "_m3"].to_numpy().reshape(-1, 315)

    start = q("opening_shallow")
    end = q("closing_shallow")
    spill = q("closing_spill")
    capacity = q("capacity")
    np.testing.assert_array_equal(q("hill_recharge"), supply)
    channel = pq.read_table(folder / "chnwb.parquet", columns=["Area (m^2)", "Dp (mm)"])
    # GW6 channel report accumulates 24 single-precision depths.
    debit = channel[0].to_numpy() * channel[1].to_numpy() / 1000
    np.testing.assert_allclose(debit, q("channel_recharge").ravel(), rtol=26 * 2**-23)
    assert (start[0] == 0).all() and (q("spill_admitted")[0] == 0).all()
    assert np.all((end >= 0) & (end <= capacity)) and spill.min() >= 0
    np.testing.assert_array_equal(start[1:], end[:-1])
    np.testing.assert_array_equal(q("spill_admitted")[1:], spill[:-1])
    withdrawal = start * (-np.expm1(-1.0 / turnover_days))
    np.testing.assert_allclose(q("spring"), frac * withdrawal, rtol=1e-12)
    np.testing.assert_allclose(q("deep_seepage"), (1 - frac) * withdrawal, rtol=1e-12)
    np.testing.assert_allclose(
        end + spill,
        start - withdrawal + q("hill_recharge") + q("channel_recharge"),
        atol=1e-10,
        rtol=1e-12,
    )
    np.testing.assert_allclose(
        q("deep_seepage").sum(axis=1), gw.deep_seepage_m3, rtol=1e-12
    )
    r = gw.opening_aquifer_m3
    assert r.iloc[0] == 0
    np.testing.assert_array_equal(r.iloc[1:], gw.closing_aquifer_m3.iloc[:-1])
    factor = r * 1000 / gw.basin_area_m2 * recession()
    np.testing.assert_allclose(
        gw.regional_gain_m3, r * factor / (1 + factor), rtol=1e-12
    )
    np.testing.assert_allclose(
        gw.closing_aquifer_m3, r / (1 + factor) + gw.deep_seepage_m3, rtol=1e-12
    )
    return {
        "capacity_m3": capacity[0].sum(),
        "hill_recharge_m3": q("hill_recharge").sum(),
        "channel_recharge_m3": q("channel_recharge").sum(),
        "spill_m3": q("spill_admitted").sum(),
        "spring_m3": q("spring").sum(),
        "regional_gain_m3": gw.regional_gain_m3.sum(),
        "closing_m3": end[-1].sum() + spill[-1].sum() + gw.closing_aquifer_m3.iloc[-1],
        "reach_error_m3": abs(q("shallow_residual")).max(),
        "aquifer_error_m3": gw.aquifer_residual_m3.abs().max(),
        "basin_daily_error_m3": gw.basin_residual_m3.abs().max(),
        "basin_total_error_m3": gw.basin_residual_m3.sum(),
    }


def check_gauge(folder, g):
    assert not g.mass_without_water.any()
    np.testing.assert_allclose(
        np.stack(g.class_kg).sum(axis=1), g.sediment_kg, rtol=1e-12
    )
    table = pq.read_table(
        folder / "gauge_interval.parquet",
        columns=["date", "start_s", "sediment_kg", "gauge_m3", "class_kg"],
    )
    np.testing.assert_array_equal(
        table["date"].to_numpy(), DATES.values.astype("datetime64[D]").repeat(144)
    )
    np.testing.assert_array_equal(
        table["start_s"].to_numpy(), np.tile(np.arange(0, 86400, 600), len(g))
    )
    for field in ("sediment_kg", "gauge_m3"):
        np.testing.assert_allclose(
            table[field].to_numpy().reshape(-1, 144).sum(axis=1), g[field], rtol=1e-12
        )
    grains = table["class_kg"].combine_chunks().values.to_numpy().reshape(-1, 144, 5)
    assert np.isfinite(grains).all() and grains.min() >= 0
    np.testing.assert_allclose(grains.sum(axis=1), np.stack(g.class_kg), rtol=1e-12)


def main(root, out):
    out.mkdir(exist_ok=True)
    table = water(root)
    save(table, out / "water.csv")
    selected = table.iloc[0]["run"]
    obs, loads, event, _windows = score.observations()
    soil = readgrid()
    historic = pd.read_csv(
        HERE.parent / "calibration/results/daily.csv",
        index_col="date",
        parse_dates=["date"],
        engine="pyarrow",
    )
    np.testing.assert_allclose(loads, historic.observed, rtol=1e-13)
    daily = historic[["observed", "event", "F"]].copy()
    daily["D10"] = historic.control
    daily["D10fit"] = historic.K2power4
    flows = pd.DataFrame({"observed": obs.loc[loads.index].mean_m3_s})
    water_checks = []
    checks = []
    balances = []
    beds = []
    supply = check_sources(root)
    for case in WATER:
        gw = gauge(root / case)
        flows[case] = gw.loc[loads.index].gauge_m3 / 86400
        water_checks.append(
            dict(
                run=case,
                **ledger(root / case / "out/interchange", WATER[case], gw, supply),
            )
        )
    save(pd.DataFrame(water_checks), out / "stores.csv")
    flows.to_csv(out / "flows.csv", index_label="date")
    for name in [*WATER, *list(soil)[1:]]:
        params = soil.get(name, soil["control"])
        case = root / name
        folder = case / "out/interchange"
        g = gauge(case)
        check_gauge(folder, g)
        k = float("%.12g" % (params["k"] * 1e-6))
        c = params["critical_pa"]
        cfg = tomllib.loads((case / "runs/width.toml").read_text())["inputs"]
        assert cfg["channel_sediment"] == {
            "settling_factor": params["settling"],
            "remobilization_share": params["share"],
        }
        assert cfg["r3_response"] == {
            "settling_exponent": params["power"],
            "onset_ratio": params["onset_pa"] / c,
        }
        expected = name if name in WATER else selected
        ref = root / expected
        assert sha(case / "runs/gw.channel.toml") == sha(ref / "runs/gw.channel.toml")
        assert sha(case / "runs/pw0.str") == sha(root / "local0/runs/pw0.str")
        data, check = audit(
            case,
            name,
            315,
            916,
            "1992-12-31",
            sha(ref / "out/interchange/chanwb.parquet"),
            erodibility=k,
            critical=c,
        )
        # channel.rs reports the integrated daily volume as f32.
        np.testing.assert_array_equal(data.volume_m3, g.routed_m3.astype("float32"))
        np.testing.assert_allclose(
            data.outlet_kg, g.sediment_kg, rtol=1e-12, atol=1e-12
        )
        if name not in WATER:
            ref_g = gauge(ref)
            for col in ["gauge_m3", "routed_m3", "gauge_peak_m3_s", "regional_gain_m3"]:
                np.testing.assert_array_equal(g[col], ref_g[col])
        if not checks:
            source = data.hills_kg.copy()
        np.testing.assert_array_equal(data.hills_kg, source)
        check.update(
            channel_soil_sha256=sha(case / "runs/pw0.sol"),
            run_sha256=sha(case / "runs/width.toml"),
            gw_sha256=sha(case / "runs/gw.channel.toml"),
        )
        checks.append(check)
        t = data.loc[loads.index].copy()
        t["volume_m3"] = g.loc[loads.index].gauge_m3
        daily[name] = t.outlet_kg
        for period, mask in [
            ("all", event >= 0),
            ("storms", event > 0),
            ("outside", event == 0),
            ("1986 floods", event.isin([22, 23])),
        ]:
            block = t[mask]
            row = summarize(name, period, block, obs.mean_m3_s, loads)
            row.update(
                pickup_t=block.released_kg.sum() / 1000,
                deposit_t=block.deposited_kg.sum() / 1000,
            )
            balances.append(row)
        d = pd.read_parquet(
            folder / "sediment.channel.daily.parquet",
            columns=[
                "bed_storage_end_kg",
                "bed_remobilization_kg",
                "sediment_export_kg",
            ],
        )
        lo, hi = DATES.get_indexer([loads.index[0], loads.index[-1]])
        storage = d.bed_storage_end_kg.to_numpy().reshape(-1, 315)
        gain = storage[hi] - storage[lo - 1]
        for i in sorted(
            {739, 759, 821, 916, 602 + int(gain.argmax()), 602 + int(gain.argmin())}
        ):
            part = d.iloc[i - 602 :: 315].iloc[lo : hi + 1]
            beds.append(
                {
                    "run": name,
                    "reach": i,
                    "change_t": gain[i - 602] / 1000,
                    "pickup_t": part.bed_remobilization_kg.sum() / 1000,
                    "export_t": part.sediment_export_kg.sum() / 1000,
                }
            )
    daily.to_csv(out / "daily.csv", index_label="date")
    monthly = []
    for month, d in daily.groupby(daily.index.month):
        for key in d.columns.drop("event"):
            other = d.event == 0
            monthly.append(
                {
                    "month": month,
                    "run": key,
                    "other_days": other.sum(),
                    "other_t": d.loc[other, key].sum() / 1000,
                    "storm_days": (~other).sum(),
                    "storms_t": d.loc[~other, key].sum() / 1000,
                }
            )
    save(pd.DataFrame(monthly), out / "months.csv")
    annual = []
    for year, d in daily.groupby(daily.index.year):
        for key in d.columns.drop("event"):
            load = d[key]
            annual.append(
                {
                    "year": year,
                    "run": key,
                    "days": len(d),
                    "total_t": load.sum() / 1000,
                    "storms_t": load[d.event > 0].sum() / 1000,
                    "other_t": load[d.event == 0].sum() / 1000,
                    "peak_date": load.idxmax().date(),
                    "peak_t": load.max() / 1000,
                }
            )
    save(pd.DataFrame(annual), out / "annual.csv")
    for rows, filename in [(checks, "audit"), (balances, "budgets"), (beds, "beds")]:
        save(pd.DataFrame(rows), out / (filename + ".csv"))
    metrics(out, out)
    results = pd.read_csv(out / "scores.csv").set_index("run")
    for key in ["F", "D10", "D10fit"]:
        prior = (
            pd.read_csv(HERE.parent / "calibration/results/scores.csv")
            .set_index("run")
            .loc[{"F": "F", "D10": "control", "D10fit": "K2power4"}[key]]
        )
        np.testing.assert_allclose(results.loc[key], prior, rtol=1e-10)
    print(
        results.loc[[selected, *list(soil)[1:]]].sort_values("objective")[
            ["objective", "sim_t", "sim_events_t", "sim_outside_t", "hit"]
        ]
    )
    manifest = json.loads((root / "output/H.recharge.json").read_text())
    (out / "generation.json").write_text(
        json.dumps(
            {
                "hill": manifest["hill"]["sha256"],
                "receipt": manifest["receipt"]["sha256"],
                "input_manifest": sha(root / "inputs.json"),
                "recession": recession(),
                "water": selected,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
