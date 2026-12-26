"""Audit the frozen dry windows using archived forcing and one-layer snow ledgers."""

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from stations import HERE, SITES, spells

sys.path.insert(0, str(HERE.parent / "mixing"))

# isort: split
from mixing import CODES, DATES, ledger, observations
from replay import FIELDS, stream

MAIN = "hp-daily"
KEY = ["site", "event"]


def terms(x, air, dew):
    """The dry MELT equation in mm equivalent, evaluated independently in f64."""
    temp = 1.8 * air
    td = 1.8 * dew
    wind = x.wind * 3600 / 1609
    solar = 25.4 * 0.0607 * x.rad * (1 - x.cover)
    thermal = 25.4 * 0.025 * temp / 24
    cloud = -25.4 * 0.84 * (1 - x.cloud) * (1 - x.cover) / 24
    forced = (
        25.4
        * 0.0084
        / 24
        * wind
        * (1 - 0.8 * x.cover)
        * (0.22 * temp + 0.78 * td)
        * 1.57
        * 10 ** (-1 / 6)
    )
    sheltered = 25.4 * 0.045 / 24 * temp * np.where(wind > 0, 0.8 * x.cover, 1.0)
    return pd.DataFrame(
        {
            "solar": solar,
            "thermal": thermal,
            "cloud_loss": cloud,
            "forced": forced,
            "sheltered": sheltered,
        }
    )


def source(path, days, stats):
    raw = stream(path)
    stats["forcing_sha256"] = hashlib.sha256(raw).hexdigest()
    continuous = np.flatnonzero(raw[:, 0, 1] == 0)
    ix = pd.Index(raw[continuous, 0, 0]).get_indexer(days)
    assert min(ix) >= 0
    x = pd.DataFrame(raw[continuous[ix]].reshape(-1, len(FIELDS)), columns=FIELDS)
    assert (x.hour.to_numpy().reshape(-1, 24) == np.arange(1, 25)).all()
    assert np.array_equal(x.date, np.repeat(days, 24))
    assert not x.p.any() and not x.rain.any()
    # Tag zero is the older continuous pack. Only meteorology is shared.
    parts = terms(x, x.temp, x.dew)
    active = (x.avg >= 0) & (x.d0 > 0)
    native = x[["a", "b", "c", "d"]].to_numpy() * 25.4
    check = np.array(
        [
            parts.solar,
            parts.thermal + parts.cloud_loss,
            parts.forced + parts.sheltered,
            np.zeros(len(x)),
        ]
    ).T
    err = abs(native - np.where(active.to_numpy()[:, None], check, 0))
    assert (err <= 64 * np.finfo("f4").eps * (1 + abs(check))).all()
    stats["term_max_mm"] = err.max()
    return pd.concat(
        [
            x[["hour", "avg", "temp", "dew", "h4", "rad", "wind", "cover", "cloud"]],
            parts,
        ],
        axis=1,
    )


def select(path, dates, stats):
    h = ledger(path, "hours", 16, stats)
    t = ledger(path, "temperature", 5, stats)
    ix = pd.Index(h[:, 0, 0]).get_indexer(dates)
    assert len(h) == len(t) and (h[:, :, 1] == np.arange(1, 25)).all()
    # Alternate histories may have run out of ice before this matched date.
    # No winter dispatch then implies no melt, verified against daily WAT.
    a = h[ix].copy()
    thermal = t[ix].copy()
    a[ix < 0] = 0
    thermal[ix < 0] = np.nan
    assert (a[:, :, 2:4] == 0).all()
    assert (a[ix >= 0, :, 0] == np.array(dates)[ix >= 0, None]).all()
    stats["undispatched_days"] = (ix < 0).sum()
    return a.reshape(-1, 16), thermal.reshape(-1, 5)


def frame(site):
    pieces = []
    events = spells()
    for e in events[events.site == site].itertuples():
        days = pd.date_range(e.first, e.end)
        pieces.append(
            pd.DataFrame(
                {
                    "site": site,
                    "event": e.event,
                    "year": e.year,
                    "day": days,
                    "number": np.arange(len(days)) + 1,
                    "cold": e.cold,
                    "within": e.within,
                }
            )
        )
    z = pd.concat(pieces, ignore_index=True)
    assert z.day.is_unique
    o = observations(site).reindex(DATES)
    obs = o.loc[z.day].reset_index(drop=True)
    assert (obs.obs_p == 0).all() and (obs.obs_open > 0).all()
    for field in ["obs_open", "obs_swe", "obs_high", "obs_low", "strict"]:
        z[field] = obs[field]
    z["obs_loss"] = obs.obs_open - obs.obs_swe
    return z


def history(root, site, mode, case, arm, days):
    tag = f"{mode}-{case}"
    path = Path(str(site)) / tag
    stats = {"site": site, "mode": mode, "case": case, "arm": arm}
    dates = (days.day.dt.year * 1000 + days.day.dt.day_of_year).to_numpy()
    model = root / "load/creep" / path
    weather = root / "retention" / path
    for name in [
        tag + ".toml",
        case.split("-")[1] + ".cli.parquet",
        "p195.man",
        "p195.slp",
        "p195.sol",
        "pmetpara.txt",
        "gwcoeff.txt",
    ]:
        assert (weather / name).read_bytes() == (model / arm / name).read_bytes(), name
    # Shared meteorology for the two daily-air phase rules, including bare RST dates.
    if case == "rst-daily":
        weather = weather.with_name(mode + "-" + MAIN)
    x = source(weather, dates, stats)
    a, t = select(model / (arm + "-audit"), dates, stats)
    air, start, pre, warm, end = t.T
    has = np.isfinite(air)
    assert np.array_equal(air[has], x.temp[has])
    _, _, _, _, i0, l0, _, m, i, l, _, _, _, out, _, _ = a.T
    x["ice_c"], x["pre_c"], x["end_c"], x["warm_h"] = start, pre, end, warm
    x["s0"], x["s1"] = 1000 * (i0 + l0), 1000 * (i + l)
    x["l0"], x["l1"] = l0 * 1000, l * 1000
    x["melt_mm"], x["release"] = 1000 * m, 1000 * out
    x["signed"] = x.solar + x.thermal + x.cloud_loss + x.forced + x.sheltered
    x["gate"] = x.avg >= 0
    x["potential"] = x.signed.clip(lower=0).where(x.gate, 0.0)
    x["active"] = i0 > 0
    expected = np.minimum(x.potential, 1000 * i0)
    stats["melt_max_mm"] = abs(x.melt_mm - expected).max()
    scale = (
        1
        + x.solar.abs()
        + x.thermal.abs()
        + x.cloud_loss.abs()
        + x.forced.abs()
        + x.sheltered.abs()
    )
    assert (abs(x.melt_mm - expected) <= 64 * np.finfo("f4").eps * scale).all()
    eps = np.finfo("f8" if mode == "D" else "f4").eps
    residual = x.s0 - x.s1 - x.release
    assert (abs(residual) <= 32 * eps * x.s0).all()
    assert (abs(x.l0 + x.melt_mm - x.l1 - x.release) <= 32 * eps * x.s0).all()
    stats["closure_max_mm"] = abs(residual).max()
    stats["ice_limited_hours"] = ((m == i0) & (m > 0)).sum()
    stats["bare_hours"] = (i0 == 0).sum()
    if arm == "zero":
        assert not l0.any() and not l.any() and np.array_equal(m, out)
    if case == MAIN and mode == "D" and arm == "zero":
        assert (i0 > 0).all() and (i > 0).all()
    x = pd.concat([days.loc[days.index.repeat(24)].reset_index(drop=True), x], axis=1)
    assert (x.groupby(KEY, sort=False).s1.shift().fillna(x.s0) == x.s0).all()
    x["time"] = x.day + pd.to_timedelta(x.hour, unit="h")
    wat = pd.read_parquet(
        model / arm / "out/interchange/H.wat.parquet",
        columns=["year", "julian", "OFE", "P", "Snow-Water", "RM"],
    )
    np.testing.assert_array_equal(wat.year.astype(int) * 1000 + wat.julian, CODES)
    assert (wat.OFE == 1).all()
    wat = wat.set_index(DATES).loc[days.day]
    assert not wat.P.any()
    for name, v in [
        ("Snow-Water", x.s1.to_numpy()[23::24]),
        ("RM", x.release.to_numpy().reshape(-1, 24).sum(1)),
    ]:
        err = abs(wat[name].to_numpy() - v)
        assert (err <= (np.finfo("f4").eps + 32 * eps) * v).all()
        stats[name + "_max_mm"] = err.max()
    return x, stats


def run(root, out):
    audits = []
    results = []
    pairs = []
    for site in SITES:
        days = frame(site)
        for case, arm in [
            (MAIN, "zero"),
            (MAIN, "pore"),
            ("hp-embedded", "zero"),
            ("rst-daily", "zero"),
        ]:
            for mode in "DS":
                x, stats = history(root, site, mode, case, arm, days)
                audits.append(stats)
                series = x.groupby(KEY, sort=False).agg(
                    opening=("s0", "first"),
                    closing=("s1", "last"),
                    liquid_open=("l0", "first"),
                    liquid_close=("l1", "last"),
                    melt_mm=("melt_mm", "sum"),
                    release=("release", "sum"),
                    potential=("potential", "sum"),
                )
                series["case"], series["mode"], series["arm"] = case, mode, arm
                results.append(series)
                if case == MAIN and arm == "zero" and mode == "S":
                    x.to_parquet(out / f"{site}-standard.parquet", index=False)
                if mode == "D":
                    ref = x
                    if case == MAIN and arm == "zero":
                        x.to_parquet(out / f"{site}.parquet", index=False)
                else:
                    for field in ["s0", "melt_mm", "release", "s1"]:
                        diff = abs(x[field] - ref[field])
                        j = diff.idxmax()
                        pairs.append(
                            {
                                "site": site,
                                "case": case,
                                "arm": arm,
                                "field": field,
                                "time": x.time[j],
                                "max_abs_mm": diff[j],
                                "D": ref[field][j],
                                "S": x[field][j],
                                "sum_D": ref[field].sum(),
                                "sum_S": x[field].sum(),
                            }
                        )
        print(site, "verified", flush=True)
    for name, records in [
        ("audit", pd.DataFrame(audits)),
        ("paired", pd.DataFrame(pairs)),
        ("controls", pd.concat(results).reset_index()),
    ]:
        records.to_csv(HERE / (name + ".csv"), index=False, float_format="%.10g")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
