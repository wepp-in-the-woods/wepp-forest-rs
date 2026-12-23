"""S13 soil budgets from archived calibrated WAT, PASS and field records only."""

import gzip
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
S12 = HERE.parents[1] / "20261223_blackwood_diagnosis" / "drainage"
WARD = HERE.parents[3] / "tests/fixtures/blackwood_snow/observations/848-soil.json.gz"
DATES = pd.date_range("1980-01-01", "2025-12-31")
DAY = pd.Timedelta(days=1)
HILLS = (14, 16, 417, 572)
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


def read(archive, mode, hill):
    folder = archive / mode / "hills" / str(hill) / "interchange"
    w = pd.read_parquet(folder / "H.wat.parquet")
    p = pd.read_parquet(folder / "H.pass.parquet")
    area = w.loc[w.sim_day_index == 1, "Area"].values
    n = len(area)
    np.testing.assert_array_equal(w.OFE, np.tile(np.arange(1, n + 1), len(DATES)))
    np.testing.assert_array_equal(w.Area, np.tile(area, len(DATES)))
    for table, days in [(w, DATES.repeat(n)), (p, DATES)]:
        np.testing.assert_array_equal(table.year, days.year)
        np.testing.assert_array_equal(table.julian, days.day_of_year)
        assert table.wepp_id.eq(hill).all()
    assert not w[["Tile", "Irr", "frozwt"]].any().any()
    assert not p[["drrunv", "gwdsv"]].any().any()

    def planes(field):
        return w[field].to_numpy().reshape(len(DATES), n)

    def mean(field):
        return np.average(planes(field), weights=area, axis=1)

    # Net internal transfers vanish at hill scale. Compare the lateral
    # link independently before retaining just PASS at the toe.
    runon = planes("SubRIn") * area
    lat = planes("latqcc") * area
    eps = 32 * np.finfo(np.float32).eps  # S12 hourly debit budget
    if n > 1:
        np.testing.assert_allclose(runon[:, 1:], lat[:, :-1], rtol=eps)
    np.testing.assert_allclose(lat[:, -1], p.sbrunv * 1000, rtol=eps)
    np.testing.assert_allclose(
        planes("Q")[:, -1] * area.sum(), p.runvol * 1000, rtol=eps
    )
    x = pd.DataFrame(index=DATES)
    x["rm"] = mean("RM")
    x["et"] = mean("Ep") + mean("Es") + mean("Er")
    x["deep"] = mean("Dp")
    x["internal_lat"] = runon.sum(axis=1) / area.sum()
    x["surface"] = p.runvol.values * 1000 / area.sum()
    x["lateral"] = p.sbrunv.values * 1000 / area.sum()
    x["base"] = p.gwbfv.values * 1000 / area.sum()
    x["delivery"] = x.surface + x.lateral + x.base
    # The reservoir pays today's base at the next update. Work with
    # post-payment stock so recharge and release appear on the same day.
    stocks = {
        "swe": mean("Snow-Water"),
        "soil": mean("SoilWaterTotal"),
        "carry": mean("InterceptionStorage"),
        "gw": x.base * (1 / 0.04 - 1),
    }
    for name, stock in stocks.items():
        s = pd.Series(stock, index=DATES)
        x[name + "0"] = s.shift()
        x["d_" + name] = s.diff()
    x["gw_error"] = x.deep - x.base - x.d_gw
    x["residual"] = x.rm - x.et - x.d_carry - x.d_soil - x.lateral - x.surface - x.deep
    # event::interception caps live and residue mass at 8000 kg/ha.
    # At most one such request for each, and none for residue under snow.
    cap = 0.000627 * 8000 - 3.73349e-8 * 8000**2  # mm at complete cover
    max_int = np.where(planes("Snow-Water") > 0, cap, 2 * cap)
    x["capture_high"] = np.average(
        np.minimum(max_int, planes("RM")), weights=area, axis=1
    )
    # The reported carry change is a lower bound on net capture.
    # Remove unreported surface/transit changes before bounding intake.
    available = x.rm - x.surface - x.residual
    x["entry_low"] = available - x.capture_high
    x["entry_high"] = available - x.d_carry
    uniform = np.ptp(planes("RM"), axis=1) == 0
    return x, pd.Series(np.where(uniform, planes("RM")[:, 0], np.nan), index=DATES)


def windows():
    for date, n in EVENTS:
        days = pd.date_range(date, periods=n)
        yield date, n, "event", days
        for lag in [2, 7]:
            yield date, n, f"next{lag}", pd.date_range(days[-1] + DAY, periods=lag)


def reduce(x, days, average=False):
    z = x.loc[days]
    opening = z.filter(regex="0$")
    amounts = z.drop(columns=opening.columns).sum()
    stocks = opening.mean() if average else opening.iloc[0]
    return dict(days=len(z), **stocks, **amounts)


def soil(archive):
    ledgers, audit, event, direct = {}, [], [], []
    hours = pd.read_csv(S12 / "hours.csv", parse_dates=["date"])
    for mode, k in [("distributed", "D"), ("standard", "S")]:
        for h in HILLS:
            x, uniform = read(archive, mode, h)
            ledgers[k, h] = x, uniform
            z = x.loc["1982":]
            worst = z.residual.abs().idxmax()
            r = {
                "mode": k,
                "hill": h,
                "date": worst,
                "residual": z.at[worst, "residual"],
                "partial_sum": z.residual.sum(),
                "from_day2": x.residual.sum(),
                "max_abs_gw_error": z.gw_error.abs().max(),
                "rm": z.rm.sum(),
                "delivery": z.delivery.sum(),
            }
            if k == "D":
                log = (archive / mode / f"{h}.log").read_text()
                m = re.search(r"balance=hill .*?max_signed_m3=(\S+) .*?at=(.+)", log)
                r.update(internal_max_m3=float(m[1]), at=m[2])
            audit.append(r)
            for start, n, phase, dates in windows():
                event.append(
                    dict(
                        mode=k,
                        hill=h,
                        start=start,
                        length=n,
                        phase=phase,
                        **reduce(x, dates),
                    )
                )
            if h in (417, 572):
                # This trace includes every soil input and return. H417
                # OFEs have equal area. H572 has just one OFE.
                a = hours[(hours.model == k) & (hours.hill == h)]
                for date, g in a.groupby("date"):
                    row = x.loc[date]
                    intake = g.input.sum() / g.ofe.nunique() - row.internal_lat
                    returned = g.returned.sum() / g.ofe.nunique()
                    direct.append(
                        {
                            "mode": k,
                            "hill": h,
                            "date": date,
                            "intake": intake,
                            "returned": returned,
                            "net": intake - returned,
                            "rm": row.rm,
                            "surface": row.surface,
                            "capture": row.rm
                            - row.surface
                            - intake
                            + returned
                            - row.residual,
                            "d_carry": row.d_carry,
                            "et": row.et,
                            "entry_low": row.entry_low,
                            "entry_high": row.entry_high,
                        }
                    )
    return ledgers, audit, event, direct


def matched(ledgers):
    x, p = ledgers["D", 14]
    y, q = ledgers["D", 16]
    exact = DATES[
        (DATES.year >= 1982)
        & DATES.month.isin([11, 12, 1, 2, 3])
        & p.eq(q)
        & p.gt(0)
        & x.swe0.eq(0)
        & y.swe0.eq(0)
    ]
    flow = pd.read_csv(S12 / "flows.csv", parse_dates=["date"]).set_index("date")
    spells = pd.read_csv(S12 / "spells.csv", parse_dates=["date"])
    ends = spells.loc[(spells.clock == "liquid") & (spells.model == "obs"), "date"]
    dry = (x.rm + y.rm).eq(0)
    masks = {
        "nd_outside": flow.index[~flow.obs20],
        "nd_inside": flow.index[flow.obs20],
        "exact": exact,
        "basin_last": ends,
    }
    for n in [2, 7]:
        final = exact[dry.rolling(n).sum().shift(-n).loc[exact].eq(n)]
        masks[f"exact_before{n}"] = final
        for label, dates in [("exact", final), ("basin", ends)]:
            masks[f"{label}_next{n}"] = pd.DatetimeIndex(
                [d + i * DAY for d in dates for i in range(1, n + 1)]
            )
    pairs, totals = [], []
    for (k, hill), (x, _) in ledgers.items():
        for label, dates in masks.items():
            if hill > 16 and label.startswith("exact"):
                continue
            totals.append(
                dict(
                    mode=k, hill=hill, selection=label, **reduce(x, dates, average=True)
                )
            )
        if hill > 16:
            continue
        for d in exact:
            pairs.append(
                dict(
                    mode=k,
                    hill=hill,
                    date=d,
                    dry2=d in masks["exact_before2"],
                    dry7=d in masks["exact_before7"],
                    **x.loc[d],
                )
            )
    return pairs, totals


def ward():
    with gzip.open(WARD) as f:
        data = json.load(f)[0]["data"]
    field = {}
    for series in data:
        el = series["stationElement"]
        z = pd.DataFrame(series["values"])
        z.index = pd.to_datetime(z.date)
        if el["elementCode"] == "STN":
            z.value = (z.value - 32) * 5 / 9
        field[el["elementCode"], -el["heightDepth"]] = z
    dates = DATES[(DATES >= "2003-11-01") & DATES.month.isin([11, 12, 1, 2, 3])]
    rows, events = [], []
    for depth in [2, 8, 20]:
        t, s = (field[name, depth] for name in ["STN", "SMS"])
        for subset in ["reported", "V"]:
            fields = [z.reindex(dates) for z in (t, s)]
            a, b = [
                z.value if subset == "reported" else z.value.where(z.qcFlag == "V")
                for z in fields
            ]
            rows.append(
                {
                    "inches": depth,
                    "subset": subset,
                    "days": len(dates),
                    "n_temp": a.count(),
                    "below_zero": (a < 0).sum(),
                    "at_zero": (a == 0).sum(),
                    "min_C": a.min(),
                    "median_C": a.median(),
                    "n_sms": b.count(),
                    "median_pct": b.median(),
                    "sms_below_zero_n": b[a < 0].count(),
                    "sms_below_zero_pct": b[a < 0].median(),
                    "sms_above_zero_pct": b[a > 0].median(),
                }
            )
        event_dates = sorted({d for _, _, _, dates in windows() for d in dates})
        for d in event_dates:
            r = {"date": d, "inches": depth}
            for name, z in [("temp_C", t), ("sms_pct", s)]:
                if d in z.index:
                    row = z.loc[d]
                    r.update(
                        {
                            name: row.value,
                            name + "_qc": row.qcFlag,
                            name + "_qa": row.qaFlag,
                        }
                    )
            events.append(r)
    return rows, events


def trace(ledgers, archive, work):
    """Recover gross intake and changes in storage from archived S9 control traces."""
    sys.path.insert(0, str(S12.parent / "storm"))
    import verify

    rows = []
    for h in HILLS:
        folder = work / "work" / str(h)
        # The S9 verifier compares every generated daily payload byte
        # for byte, here against the actual S12 HBP for this hill.
        _, summed, count = verify.read(folder, archive / "distributed", h)
        terminal = {}
        for line in (folder / "trace").read_text().splitlines():
            if line.startswith("PLANE,1,"):
                _, _, y, j, i, *values = line.split(",")
                if int(i) == count:
                    terminal[int(y), int(j)] = dict(
                        zip(verify.fields, map(float, values))
                    )
        x, _ = ledgers["D", h]
        for index, start in enumerate(verify.events.values()):
            for offset, day in enumerate(pd.date_range(start, periods=4)):
                v = dict(zip(verify.fields, summed[index, 0, offset]))
                toe = terminal[day.year, day.day_of_year]
                unit = 1000 / v["area_m2"]
                mobile, retained, transit, soil = (
                    (v[f"{name}_close_m3"] - v[f"{name}_open_m3"]) * unit
                    for name in ("mobile", "retained", "transit", "soil")
                )
                rm, net, entry, reinfil, returned, et, deep = (
                    v[name + "_m3"] * unit
                    for name in (
                        "liquid",
                        "net",
                        "entry",
                        "reinfiltration",
                        "returns",
                        "soil_et",
                        "deep",
                    )
                )
                surface = toe["outlet_m3"] * unit
                lateral = toe["lat_out_m3"] * unit
                row = x.loc[day]
                np.testing.assert_allclose(
                    [rm, surface, lateral, deep],
                    [row.rm, row.surface, row.lateral, row.deep],
                    rtol=32 * np.finfo(np.float32).eps,
                )
                rows.append(
                    {
                        "hill": h,
                        "date": day,
                        "offset": offset,
                        "rm": rm,
                        "capture": rm - net,
                        "entry": entry,
                        "reinfiltration": reinfil,
                        "returned": returned,
                        "d_mobile": mobile,
                        "d_retained": retained,
                        "d_transit": transit,
                        "d_soil": soil,
                        "deep": deep,
                        "soil_et": et,
                        "surface": surface,
                        "lateral": lateral,
                        "surface_error": net
                        - entry
                        + returned
                        - mobile
                        - retained
                        - transit
                        - surface,
                        "soil_error": entry - et - deep - returned - soil - lateral,
                        "wat_error": row.residual - mobile - retained - transit,
                    }
                )
    return rows


def main(archive, work, out):
    ledgers, audit, event, direct = soil(archive)
    pairs, totals = matched(ledgers)
    field, storms = ward()
    out.mkdir(exist_ok=True, parents=True)
    for name, rows in {
        "audit": audit,
        "events": event,
        "intake": direct,
        "matched": pairs,
        "totals": totals,
        "ward": field,
        "sensors": storms,
        "trace": trace(ledgers, archive, work),
    }.items():
        pd.DataFrame(rows).to_csv(
            out / f"{name}.csv", index=False, float_format="%.12g"
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
