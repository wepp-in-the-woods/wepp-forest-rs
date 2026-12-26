"""Compare precipitation on existing snow and account for the Cedar response."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from ledger import DATES, FIELDS, daily, read
from overlap import DAYS

HERE = Path(__file__).resolve().parent
STORAGES = ["swe", "soil", "ice", "carry"]
FLUXES = ["precip", "liquid", "et", "deep", "surface", "lateral", "base"]
EVENTS = pd.date_range("1999-11-22", "1999-11-30").append(
    pd.date_range("2002-04-11", "2002-04-16")
)


def save(out, file, rows):
    pd.DataFrame(rows).to_csv(out / f"{file}.csv", index=False, float_format="%.10g")


def rain(archive, work, out):
    rows = []
    cases = []
    controls = pd.read_csv(HERE.parent / "melt/controls.csv", index_col="basin")
    for basin in ["cedar", "blackwood"]:
        x = pd.read_parquet(work / f"{basin}-S-both.parquet")
        assert x.index.equals(DAYS)
        assert (
            np.diff(x[["contact", "ge1", "ge10", "ge50", "ge100"]], axis=1) <= 1e-10
        ).all()
        assert (x.remains <= x.contact + 1e-10).all()
        assert (x[["after_loss", "new_today"]] >= -1e-10).all().all()
        d = pd.read_parquet(archive / basin / "D-both/all.parquet").loc[DAYS]
        s = pd.read_parquet(archive / basin / "S-both/all.parquet").loc[DAYS]
        x["d_rain"] = d.precip - d.snow
        x["d_precip"] = d.precip
        x["d_snow"] = d.snow
        x["d_liquid"] = d.liquid
        x["s_liquid"] = s.liquid
        x["release_during_contact"] = x.contact + x.gross_melt - x.freeze
        x["day_error"] = x.on_open_day - x.contact
        x["absolute_day_error"] = abs(x.day_error)
        for label, t in [("all", x), *x.groupby(x.index.month)]:
            a = t.sum()
            rows.append(
                dict(
                    basin=basin,
                    month=label,
                    days=len(t),
                    **a.to_dict(),
                    pct_rain=100 * a.contact / a.rain,
                    pct_precip=100 * a.contact / a.precip,
                    wind_ms=a.wind_rain / a.contact if a.contact else None,
                    dew_c=a.dew_rain / a.contact if a.contact else None,
                    max_error_date=t.day_error.abs().idxmax().date(),
                    max_signed_error=t.loc[t.day_error.abs().idxmax(), "day_error"],
                    d_daily=controls.loc[basin, "rain_on_open_snow_mm"]
                    if label == "all"
                    else None,
                )
            )
        for date, a in x.loc[EVENTS].iterrows():
            cases.append(
                dict(
                    basin=basin,
                    date=date.date(),
                    opening_swe=s.swe.shift().loc[date],
                    closing_swe=s.swe.loc[date],
                    **a.to_dict(),
                )
            )
    save(out, "overlap", rows)
    save(out, "storms", cases)


def hills(path):
    # Hill 1 has a single OFE. The beginning of day 1 has no published close.
    t = read(
        path / "1/interchange/H.wat.parquet",
        [*FIELDS, "OFE", "latqcc", "Q", "Ep", "Es", "Er", "ProfilePorosityCap"],
    )
    assert (t.pop("OFE") == 1).all()
    x = pd.DataFrame({FIELDS.get(k, k): a.ravel() for k, a in t.items()}, index=DATES)
    for k in STORAGES:
        x["opening_" + k] = x[k].shift()
    return x.loc[["1980-01-01", "1999-11-25"]]


def windows():
    for y in range(1995, 2003):
        for label, start, end in [
            ("aug_sep", "08-01", "09-30"),
            ("oct_nov", "10-01", "11-30"),
            ("dec", "12-01", "12-31"),
        ]:
            yield label, pd.date_range(f"{y}-{start}", f"{y}-{end}")
    yield "november_flood", pd.date_range("1999-11-22", "1999-11-30")
    yield "april_storm", pd.date_range("2002-04-11", "2002-04-16")
    yield "day", pd.DatetimeIndex(["1994-10-27"])
    for day in EVENTS:
        yield "day", pd.DatetimeIndex([day])


def flow(archive, work, out):
    obs = daily("daily.csv")
    n5 = pd.read_csv(HERE.parent / "n5/cedar.csv", index_col="date", parse_dates=True)
    np.testing.assert_allclose(obs.Observed.loc[DAYS], n5.obs.loc[DAYS], rtol=1e-8)
    rows = []
    p1 = []
    history = []
    reference = pd.read_parquet(archive / "cedar/S-legacy/all.parquet")
    for name in [
        "D-legacy",
        "D-both",
        "S-legacy",
        "S-both",
        "former-limit",
        "historical",
    ]:
        if name in ["historical", "former-limit"]:
            x = pd.read_parquet(work / f"{name}.parquet")
            path = work / name if name == "historical" else work / name / "hills"
        else:
            case = archive / "cedar" / name
            x = pd.read_parquet(case / "all.parquet")
            np.testing.assert_allclose(x.q, n5[name], rtol=1e-8)
            path = case / "hills"
        assert x.index.equals(DATES)
        for k in [*FLUXES, "q"]:
            # Compare against the fixed standard control including warm-up.
            scale = 86400 if k == "q" else 1
            difference = x[k] - reference[k]
            day = difference.abs().idxmax()
            history.append(
                {
                    "model": name,
                    "quantity": k,
                    "total": x[k].sum() * scale,
                    "change_total": difference.sum() * scale,
                    "largest_date": day.date(),
                    "value": x.loc[day, k],
                    "s_legacy": reference.loc[day, k],
                    "delta": difference.loc[day],
                }
            )
        for day, a in hills(path).iterrows():
            p1.append(dict(model=name, date=day.date(), **a.to_dict()))
        x["hill_gap"] = (
            x.liquid - (x.soil + x.carry).diff() - x.et - x.deep - x.surface - x.lateral
        )
        x["snow_gap"] = x.precip - x.liquid - x.swe.diff()
        for label, dates in windows():
            t = x.loc[dates]
            opening = x.loc[dates[0] - pd.Timedelta(days=1), STORAGES]
            change = t.iloc[-1][STORAGES] - opening
            rows.append(
                dict(
                    model=name,
                    window=label,
                    start=dates[0].date(),
                    end=dates[-1].date(),
                    observed_m3s=obs.Observed.loc[dates].mean(),
                    estimated_days=obs.estimated.loc[dates].sum(),
                    sim_m3s=t.q.mean(),
                    **opening.add_prefix("opening_").to_dict(),
                    **change.add_prefix("delta_").to_dict(),
                    **t[[*FLUXES, "snow_gap", "hill_gap"]].sum().to_dict(),
                )
            )
    save(out, "history", history)
    save(out, "hill1", p1)
    save(out, "cedar", rows)


if __name__ == "__main__":
    args = list(map(Path, sys.argv[1:]))
    rain(*args)
    flow(*args)
