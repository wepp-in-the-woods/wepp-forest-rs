"""Read the S12 archive and reconstruct basin water balances. No model calls."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
S12 = HERE.parents[1] / "20261223_blackwood_diagnosis"
DATES = pd.date_range("1980-01-01", "2025-12-31")
AREA = pd.read_csv(
    S12.parent / "20261222_s8_blackwood/calibration/areas.csv"
).area_m2.sum()
M3_PER_MM = AREA / 1000
STOCKS = ["swe", "carry", "soil", "gw", "c_swe", "c_water", "c_ice", "reach"]
EVENTS = [
    ("1996-12-29", 7),
    ("2002-11-06", 7),
    ("2014-11-29", 3),
    ("2017-01-08", 1),
    ("1997-01-01", 2),
    ("2005-12-31", 2),
    ("2017-01-08", 2),
    ("2018-04-07", 2),
    ("2021-10-24", 2),
]


def planes(path, cols, key):
    table = pq.ParquetFile(path).read(columns=["year", "julian", key, *cols])
    data = {k: table[k].to_numpy().reshape(len(DATES), -1) for k in table.column_names}
    assert (data.pop("year") == DATES.year.to_numpy()[:, None]).all()
    assert (data.pop("julian") == DATES.day_of_year.to_numpy()[:, None]).all()
    n = data[key].shape[1]
    assert (data.pop(key) == np.arange(1, n + 1)).all()
    return data


def hill_carry(run):
    # Interception carryover was not aggregated in S12.
    total = np.zeros(len(DATES))
    for h in range(1, 602):
        data = planes(
            run / f"hills/{h}/interchange/H.wat.parquet",
            ["Area", "InterceptionStorage"],
            "OFE",
        )
        total += (data["Area"] * data["InterceptionStorage"]).sum(axis=1)
    return total / AREA


def channels(run):
    out = run / "out"
    cols = {
        "RM": "c_rm",
        "Total Soil Water": "c_water",
        "frozwt": "c_ice",
        "Snow Water": "c_swe",
        "P": "c_p",
        "Dp": "c_deep",
        "Surf": "reach",
        "Base": "admitted",
        "latqcc": "c_lat",
        "SubRIn": "c_sub",
        "UpStrmQ": "inlet",
        "Q": "plane",
        "Ep": "ep",
        "Es": "es",
    }
    raw = planes(
        out / "interchange/chnwb.parquet",
        [f"{key} (mm)" for key in cols] + ["Area (m^2)"],
        "wepp_id",
    )
    area = raw.pop("Area (m^2)")
    assert area.shape[1] == 315 and (area == area[0]).all()
    x = pd.DataFrame(index=DATES)
    for key, name in cols.items():
        x[name] = (raw.pop(f"{key} (mm)") * area[0]).sum(axis=1) / AREA
    x["c_et"] = x.pop("ep") + x.pop("es")
    x["c_exchange"] = x.pop("plane") - x.pop("inlet")
    x["c_toe"] = x.pop("c_lat") - x.pop("c_sub")
    ledger = pd.read_csv(out / "sediment_budget.csv")
    assert (ledger.year == DATES.year).all() and (ledger.day == DATES.day_of_year).all()
    x["unmet"] = ledger.unmet_m3.to_numpy() / M3_PER_MM
    x["reported_routing_m3"] = ledger.water_residual_m3.to_numpy()
    wb = pd.read_parquet(out / "interchange/chanwb.parquet")
    assert (wb.year == DATES.year).all() and (wb.julian == DATES.day_of_year).all()
    assert (wb.Elmt_ID == 916).all()
    x["outlet"] = wb["Outflow (m^3)"].to_numpy() / M3_PER_MM
    return x


def ledger(archive, mode):
    run = archive / "P25/full" / {"D": "distributed", "S": "standard"}[mode]
    h = pd.read_csv(archive / f"{mode}.csv", index_col="date", parse_dates=True)
    q = pd.read_csv(S12 / "calibrated/daily.csv", index_col="date", parse_dates=True)
    h["carry"] = hill_carry(run)
    return account(run, h, q, mode)


def account(run, h, q, mode):
    """Check all receiving balances against the given routed outlet series."""
    assert h.index.equals(DATES) and not h[["tile", "seep", "ice"]].to_numpy().any()
    h = h.drop(columns=["tile", "seep", "ice"])
    # End of day after today's outflow debit, before tomorrow's recharge.
    rate = [
        float(line.split()[0])
        for line in (run / "runs/gwcoeff.txt").read_text().strip().splitlines()
    ]
    assert rate == [0.0, 0.04, 0.0, 1.0]
    h["gw"] = h.base * (1 / rate[1] - 1)
    h["pass_delta"] = (
        h.surface + h.lateral - h.pop("wat_surface") - h.pop("wat_lateral")
    )
    x = h.join(channels(run))
    for key in STOCKS:
        x["open_" + key] = x[key].shift()
        x["d_" + key] = x.pop(key) - x["open_" + key]
    x["snow_rem"] = x.precip - x.liquid - x.d_swe
    x["hill_rem"] = (
        x.liquid - x.d_carry - x.d_soil - x.et - x.deep - x.surface - x.lateral
    )
    x["gw_rem"] = x.deep - x.base - x.d_gw
    x["base_gap"] = x.pop("admitted") - x.base
    x["c_snow_rem"] = x.c_p - x.c_rm - x.d_c_swe
    x["c_rem"] = (
        x.c_rm - x.c_et - x.c_deep - x.d_c_water - x.d_c_ice - x.c_exchange - x.c_toe
    )
    x["routing_m3"] = (x.delivery + x.c_exchange - x.d_reach - x.outlet) * M3_PER_MM
    x["net_route"] = x.outlet - x.delivery
    x = x.loc["1982":].copy()
    assert q.index.equals(x.index) and np.isfinite(x).all().all()
    np.testing.assert_allclose(q[mode], x.outlet * M3_PER_MM / 86400, rtol=1e-11)
    x["gauge"] = q.obs * 86400 / M3_PER_MM
    x["error"] = x.outlet - x.gauge
    x["estimated"] = q.estimated
    x["native_flag"] = q.F_flag
    return x


def generated_traces(s9, d):
    """Complement the WAT stocks with the original distributed S9 traces."""
    import sys

    sys.path.insert(0, str(S12 / "storm"))
    from verify import events, fields

    def hashes(path):
        return pd.read_csv(S12 / path, index_col="hill")[["deck_sha256", "hbp_sha256"]]

    assert hashes("calibrated/distributed-passes.csv").equals(
        hashes("lateral/availability/passes-P25.csv")
    )
    cases = pd.read_csv(S12 / "storm/hills.csv").query("schedule == 'generated'").copy()
    dates = pd.DatetimeIndex(
        pd.to_datetime(cases.event.map(events))
        + pd.to_timedelta(cases.offset, unit="D")
    )
    keys = {(date.year, date.day_of_year): i for i, date in enumerate(dates)}
    counts = (
        pd.read_csv(S12.parent / "20261222_s8_blackwood/calibration/areas.csv")
        .groupby("hill")
        .size()
    )
    totals = np.zeros((len(keys), len(fields)))
    toes = np.zeros((len(keys), 2))
    for h, count in counts.items():
        values = np.full((len(keys), count, len(fields)), np.nan)
        for line in (s9 / f"work/{h}/trace").read_text().splitlines():
            if line.startswith("PLANE,1,"):
                _, _, year, j, ofe, *v = line.split(",")
                values[keys[int(year), int(j)], int(ofe) - 1] = v
        assert np.isfinite(values).all()
        totals += values.sum(axis=1)
        toes += values[:, -1, [fields.index("outlet_m3"), fields.index("lat_out_m3")]]
    t = pd.DataFrame(totals, columns=fields, index=dates)
    for k in t.columns.intersection(cases.columns):
        np.testing.assert_allclose(t[k], cases[k], rtol=1e-11)
    z = pd.DataFrame(index=dates)
    z["rm"] = t.liquid_m3
    z["interception"] = t.liquid_m3 - t.net_m3
    z["entry"] = t.entry_m3
    z["reinfiltration"] = t.reinfiltration_m3
    z["returns"] = t.returns_m3
    for k in ["mobile", "retained", "transit", "soil"]:
        z["open_" + k] = t[k + "_open_m3"]
        z["d_" + k] = t[k + "_close_m3"] - t[k + "_open_m3"]
    z["surface"], z["lateral"] = toes.T
    z["soil_et"] = t.soil_et_m3
    z["deep"] = t.deep_m3
    assert not t.tile_m3.any()
    z["soil_rem"] = z.entry - z.returns - z.soil_et - z.deep - z.lateral - z.d_soil
    moving = z.d_mobile + z.d_retained + z.d_transit
    z["surface_rem"] = t.net_m3 - z.entry + z.returns - moving - z.surface
    z["wat_rem"] = d.loc[dates, "hill_rem"] * M3_PER_MM - moving
    # PASS and WAT use single precision, including area and depth conversions.
    for a, b in [("surface", "surface"), ("lateral", "lateral"), ("rm", "liquid")]:
        np.testing.assert_allclose(
            z[a] / M3_PER_MM, d.loc[dates, b], rtol=8 * np.finfo("float32").eps
        )
    return (z / M3_PER_MM).rename_axis("date").reset_index()


def window(data):
    values = data.sum()
    for stock in STOCKS:
        values["open_" + stock] = data["open_" + stock].iloc[0]
    clean = data.loc[~data.estimated & ~data.native_flag]
    return dict(
        start=data.index[0].date(),
        end=data.index[-1].date(),
        days=len(data),
        **values,
        clean_days=len(clean),
        clean_error=clean.error.sum(),
    )


def tables(records, output):
    spells = pd.read_csv(S12 / "drainage/spells.csv", parse_dates=["date"])
    dry = spells.query("model == 'obs' and clock == 'liquid'").date
    periods = {
        "Nov-Dec": (11, 12),
        "Jan-Mar": (1, 3),
        "Apr-May": (4, 5),
        "Jun-Jul": (6, 7),
        "Apr-Jul": (4, 7),
        "annual": (1, 12),
    }
    rows, years, recession, daily, audit = [], [], [], [], []
    contrast = records["D"].select_dtypes("number") - records["S"].select_dtypes(
        "number"
    )
    examples = set()
    for mode, x in records.items():
        examples.add(x.index[0])
        for key in [
            "error",
            "outlet",
            "liquid",
            "open_swe",
            "hill_rem",
            "gw_rem",
            "routing_m3",
            "reported_routing_m3",
            "base_gap",
            "pass_delta",
            "c_rem",
            "snow_rem",
            "c_snow_rem",
        ]:
            for label, frame in [("own", x), ("D-S", contrast)]:
                date = frame[key].abs().idxmax()
                examples.add(date)
                audit.append(
                    {
                        "mode": mode,
                        "quantity": key,
                        "maximum_abs": label,
                        "date": date.date(),
                        "signed_at_date": x.at[date, key],
                        "full_sum": x[key].sum()
                        if not key.startswith("open_")
                        else None,
                    }
                )
        for start, days in EVENTS + [("2018-04-06", 3)]:
            wet = x.loc[start:].iloc[:days]
            after = x.loc[wet.index[-1] :].iloc[1:8]
            examples.update(x.loc[:start].tail(8).index)
            examples.update(wet.index)
            examples.update(after.index)
            for phase, z in [("wet", wet), ("next2", after.iloc[:2]), ("next7", after)]:
                rows.append(
                    dict(
                        mode=mode, event=start, wet_days=days, phase=phase, **window(z)
                    )
                )
    for mode, x in records.items():
        daily.append(x.loc[sorted(examples)].assign(mode=mode))
        for period, (a, b) in periods.items():
            data = x[x.index.month.isin(range(a, b + 1))]
            for year, z in data.groupby(data.index.year):
                years.append(dict(mode=mode, period=period, year=year, **window(z)))
        for t in dry:
            z = x.loc[t:].iloc[:8]
            assert not z.liquid.iloc[1:].any()
            for lag in [0, 2, 7]:
                a = z.iloc[1 : lag + 1] if lag else z.iloc[:1]
                recession.append(
                    dict(
                        mode=mode,
                        wet=t.date(),
                        lag=lag,
                        **window(a),
                        outlet_ratio=a.outlet.iloc[-1] / z.outlet.iloc[0],
                        gauge_ratio=a.gauge.iloc[-1] / z.gauge.iloc[0],
                    )
                )
    yr = pd.DataFrame(years)
    mean = (
        yr.drop(columns=["start", "end", "year"])
        .groupby(["mode", "period"], sort=False)
        .mean()
    )
    rec = pd.DataFrame(recession)

    def write(name, frame):
        frame.to_csv(output / (name + ".csv"), index=False, float_format="%.12g")

    write("events", pd.DataFrame(rows))
    write("daily", pd.concat(daily).rename_axis("date").reset_index())
    write("years", yr)
    write("means", mean.reset_index())
    write("audit", pd.DataFrame(audit))
    write(
        "recession",
        rec[
            [
                "mode",
                "wet",
                "lag",
                "start",
                "end",
                "estimated",
                "native_flag",
                "liquid",
                "d_soil",
                "d_swe",
                "d_carry",
                "et",
                "deep",
                "surface",
                "lateral",
                "base",
                "hill_rem",
                "c_exchange",
                "d_reach",
                "outlet",
                "gauge",
                "error",
                "outlet_ratio",
                "gauge_ratio",
            ]
        ],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="S12 archive with D.csv and S.csv")
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--s9",
        type=Path,
        help="Also extract generated S9.3 controls from original traces",
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    records = {m: ledger(args.archive, m) for m in "DS"}
    tables(records, args.output)
    if args.s9:
        generated_traces(args.s9, records["D"]).to_csv(
            args.output / "infiltration.csv", index=False, float_format="%.12g"
        )
