"""Check original-clock parity, live interface postings and hourly toe output."""

import io
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from campaign import CASES
from prepare import GROUP, U3, digest, path

# isort: split
from pin import ARCH
from reduce import checksame
from replay import fingerprint
from results import PANEL, load
from seasonal_u2 import hourly

STUDY = Path("/workdir/scratch/forest-u3.vXNIdDC3")
KEY = ["year", "day", "cell", "hour"]
FIELDS = [
    "year",
    "day",
    "cell",
    "hour",
    "area",
    "room_m",
    "open_m3",
    "supply_m3",
    "direct_in_m3",
    "return_in_m3",
    "entry_m3",
    "out_m3",
    "close_m3",
    "pending_m3",
    "initial_m3",
    "ice_m3",
    "lateral_in_m3",
    "lateral_m3",
    "basal_m3",
    "return_m3",
    "evaporation_m3",
    "roots_m3",
    "final_m3",
    "steps",
    "tied",
    "queued_return_m3",
]
FLUX = ["surface", "et", "basal", "lateral", "base", "delivery"]
METRICS = [*FLUX, "stock", "swe", "ice", "rain_melt", "peak"]
DATES = {
    "blackwood": ["1996-12-31", "1997-01-01", "1997-01-02", "1997-01-03"],
    "cedar": [
        "1994-10-26",
        "1994-10-27",
        "1997-03-02",
        "1999-02-24",
        "1999-11-25",
        "2002-01-25",
    ],
}


def history(p, meta):
    audit = []
    live = io.BytesIO()
    with (p / "err").open("rb") as f:
        for line in f:
            if line.startswith(b"LIVE,"):
                live.write(line[5:])
            if line.startswith(b"CLOSE,"):
                _, term, worst, drift, y, j, i, h = line.decode().strip().split(",")
                audit.append(
                    {
                        **meta,
                        "term": term,
                        "max_signed_m3": float(worst),
                        "drift_m3": float(drift),
                        **dict(zip(KEY, map(int, [y, j, i, h]), strict=True)),
                    }
                )
            if line.startswith(b"COUNT,"):
                counts = dict(
                    zip(
                        ["hours", "ice", "full", "mixed", "ties", "midnight", "steps"],
                        map(int, line.strip().split(b",")[1:]),
                        strict=True,
                    )
                )
    assert len(audit) == 5
    a = pd.read_csv(io.BytesIO(live.getvalue()), names=FIELDS)
    assert a[KEY].equals(a[KEY].sort_values(KEY)) and not a[KEY].duplicated().any()
    assert a.groupby(KEY[:3]).size().eq(24).all() and len(a) == 21 * 24 * a.cell.max()
    assert (a.loc[a.hour < 24, ["roots_m3", "evaporation_m3"]] == 0).all().all()
    for opening, end in [("open_m3", "close_m3"), ("initial_m3", "final_m3")]:
        assert np.array_equal(a.loc[a.hour > 1, opening], a.loc[a.hour < 24, end])
    # A receiver sees the previous hour's return. Its direct arrivals
    # include pending water left on the preceding edge of the grid.
    n = int(a.cell.max())

    def matrix(key):
        return a[key].to_numpy().reshape(21, n, 24)

    ret = matrix("return_m3")
    assert np.array_equal(ret[:, :-1, :], matrix("queued_return_m3")[:, 1:, :])
    assert np.array_equal(ret[:, :-1, :-1], matrix("return_in_m3")[:, 1:, 1:])
    assert np.array_equal(matrix("return_in_m3")[:, 0, :], np.zeros((21, 24)))
    a["intake_m3"] = a.direct_in_m3 + a.return_in_m3
    a["date"] = pd.to_datetime((a.year * 1000 + a.day).astype(str), format="%Y%j")
    for key, k in [
        ("pending_m3", "direct_in_m3"),
        ("queued_return_m3", "return_in_m3"),
    ]:
        q = a.set_index(["date", "cell", "hour"])[key]
        old = q[q.index.get_level_values(2) == 24].droplevel(2).reset_index()
        old.date += pd.Timedelta(days=1)
        both = old.merge(a[a.hour == 1][["date", "cell", k]], on=["date", "cell"])
        if k == "return_in_m3":
            assert (both[key] == both[k]).all()
        else:
            assert (both[key] <= both[k]).all()
    return a, audit, counts


def archived(a, b, h):
    name = f"{b}-{h}"
    log = STUDY / "first" / name / "hour.csv"
    assert (
        digest(log)
        == pd.read_csv(U3 / "identity.csv").set_index("run").at[name, "hour.csv"]
    )
    old = pd.read_csv(log)
    assert a[KEY].equals(old[KEY])
    for field in [
        "steps",
        "open_m3",
        "supply_m3",
        "entry_m3",
        "out_m3",
        "close_m3",
        "pending_m3",
    ]:
        assert np.array_equal(a[field], old[field]), (name, field)
    assert (
        (a.intake_m3 - old.in_m3).abs()
        <= np.finfo(float).eps * (old.arrivals + 1) * (a.intake_m3 + old.in_m3)
    ).all()
    return len(old)


def study(args):
    root, tag, b, h = args
    if h == 1:
        PANEL.at[(b, h), "area_m2"] = 12800
    key = {"case": tag, "basin": b, "hill": h}
    res = {
        k: []
        for k in [
            "balances",
            "coverage",
            "controls",
            "changes",
            "first",
            "dates",
            "sources",
            "hourly",
        ]
    }
    a, base, rate = run_clock(root, key, "original", res)
    x, test, shadow = run_clock(root, key, "fixed", res)
    assert res["sources"][0]["deck"] == res["sources"][1]["deck"]
    compare_hours(key, a, x, res)
    compare_days(key, base, test, rate, shadow, res)
    print("checked", tag, b, h, flush=True)
    return res


def run_clock(root, key, clock, res):
    tag, b, h = key["case"], key["basin"], key["hill"]
    p = path(root / clock, "local" + tag, b, h, "D")
    meta = {**key, "clock": clock}
    assert (p / "exit").read_text().strip() == "0"
    assert (p / "fixed-window").exists() == (clock == "fixed")
    assert (
        digest(root / "model/target/release/wepp-forest-rs")
        == (p / "binary").read_text().strip()
    )
    stats = load(p)
    daily = pd.read_parquet(p / "daily.parquet")
    a, audit, counts = history(p, meta)
    assert counts["hours"] == len(daily) * 24 * stats["columns"]
    files = 0
    matched = 0
    if clock == "original":
        if tag == "panel":
            ref = (
                path(GROUP, "localplane", b, h, "D")
                if h == 1
                else path(ARCH, "flux", b, h, "D")
            )
            files = checksame(p, ref)
            matched = archived(a, b, h)
        elif tag in ("shallow", "deepen"):
            files = checksame(p, path(GROUP, tag, b, h, "D"))
    repeated = 0
    if tag == "panel" and b == "blackwood" and h == 101:
        again = path(root / clock, "localrepeat", b, h, "D")
        repeated = checksame(p, again)
        other = history(again, meta)
        assert (audit, counts) == other[1:]
        pd.testing.assert_frame_equal(a, other[0], check_exact=True)
    res["balances"].extend(audit)
    res["coverage"].append(
        {
            **meta,
            **counts,
            "archive_files": files,
            "recorded_hours": matched,
            "repeat_files": repeated,
            **{
                k: stats[k]
                for k in [
                    "area",
                    "columns",
                    "cpu_s",
                    "rss_kib",
                    "max_kh_dt",
                    "hill_drift",
                    "hill_worst",
                ]
            },
        }
    )
    res["sources"].append(
        {
            **meta,
            "deck": fingerprint(p / "runs", (p / "runs").glob("*")),
            "outputs": fingerprint(
                p, [f for f in (p / "hills").rglob("*") if f.is_file()]
            ),
            **{k: stats[k] for k in ["wat", "pass", "hbp"]},
        }
    )
    rates = check_outlet(p, meta, stats, daily, a, res)
    return a, daily, rates


def check_outlet(p, meta, stats, daily, a, res):
    tag, b, h = meta["case"], meta["basin"], meta["hill"]
    toe = a[a.cell == stats["columns"]].copy()
    toe["total_mm"] = (toe.out_m3 + toe.return_m3) * 1000 / stats["area"]
    rates = (
        hourly(p, h, stats["area"])
        .reindex(index=daily.index, columns=range(1, 25), fill_value=0.0)
        .fillna(0.0)
    )
    simulated = toe.pivot(index="date", columns="hour", values="total_mm")
    np.testing.assert_allclose(
        simulated,
        rates.loc[simulated.index],
        rtol=5 * np.finfo("f").eps,
        atol=1e-6 / stats["area"],
    )
    # HBP assigns the rounded daily pass volume to each hour in proportion
    # to accepted water. Rebuild the fractions from the live toe journal.
    normalized = simulated.div(simulated.sum(axis=1).replace(0, 1), axis=0).mul(
        daily.loc[simulated.index, "surface"], axis=0
    )
    error = (rates.loc[simulated.index] - normalized).abs()
    # Both paths sum a day of departures, then 24 bins, with unit conversions.
    operations = toe.groupby("date").steps.sum() + 2 * simulated.shape[1] + 12
    limit = operations * np.finfo(float).eps * daily.loc[simulated.index, "surface"]
    assert error.le(limit, axis=0).all().all(), (meta, error.max(axis=1) - limit)
    res["coverage"][-1]["hbp_residual_mm"] = error.max().max()
    if tag == "panel":
        for date in DATES[b]:
            res["controls"].append(
                {
                    **meta,
                    "date": date,
                    **daily.loc[date, METRICS + ["hour"]].to_dict(),
                }
            )
        if h == 1 or (b, h) == ("blackwood", 101):
            sub = toe[toe.date.isin(pd.to_datetime(DATES[b]))]
            for r in sub.itertuples():
                res["hourly"].append(
                    {
                        **meta,
                        "date": r.date.date(),
                        "hour": r.hour,
                        "direct_mm": r.out_m3 * 1000 / stats["area"],
                        "return_mm": r.return_m3 * 1000 / stats["area"],
                        "total_mm": r.total_mm,
                        "hbp_mm": rates.at[r.date, r.hour],
                        "reconstructed_mm": normalized.at[r.date, r.hour],
                    }
                )
    return rates


def compare_hours(key, a, x, res):
    tag, b, h = key["case"], key["basin"], key["hill"]
    assert a[KEY].equals(x[KEY])
    assert np.array_equal(a.supply_m3, x.supply_m3)
    order = a.sort_values(["year", "day", "hour", "cell"]).index
    a, x = a.loc[order].reset_index(drop=True), x.loc[order].reset_index(drop=True)
    for k in ["supply_m3", "entry_m3", "out_m3", "return_m3", "lateral_m3", "final_m3"]:
        diff = (x[k] - a[k]) * 1000 / a.area
        changed = np.flatnonzero(diff)
        idx = diff.abs().idxmax()
        first = a.loc[changed[0]] if len(changed) else None
        res["first"].append(
            {
                **key,
                "term": k,
                "changed": len(changed),
                "first_date": first.date.date() if first is not None else None,
                "first_cell": first.cell if first is not None else None,
                "first_hour": first.hour if first is not None else None,
                "max_signed_mm": diff[idx],
                "date": a.date.iloc[idx].date() if len(changed) else None,
                "cell": a.cell[idx] if len(changed) else None,
                "hour": a.hour[idx] if len(changed) else None,
            }
        )
    if tag == "panel" and b == "blackwood" and h == 101:
        event = (a.year == 1997) & (a.day.isin([1, 2]))
        for left, right in zip(
            a[event].itertuples(), x[event].itertuples(), strict=True
        ):
            if not (
                left.day == 1
                and left.cell >= 24
                and 9 <= left.hour <= 11
                or left.day == 2
                and 16 <= left.cell <= 18
                and 7 <= left.hour <= 10
            ):
                continue
            for label, line in [("original", left), ("fixed", right)]:
                res.setdefault("storm", []).append(
                    {
                        "day": line.day,
                        "hour": line.hour,
                        "cell": line.cell,
                        "clock": label,
                        **{name: getattr(line, name) for name in FIELDS[4:]},
                    }
                )


def compare_days(key, base, test, rate, shadow, res):
    b = key["basin"]
    delta = test - base
    evaluation = delta.loc["1982" : "2002" if b == "cedar" else "2025"]
    years = evaluation.index.year.nunique()
    for k in METRICS:
        i = delta[k].abs().idxmax()
        changed = delta.index[delta[k] != 0]
        res["changes"].append(
            {
                **key,
                "term": k,
                "first": changed[0].date() if len(changed) else None,
                "days_changed": len(changed),
                "max_date": i.date() if len(changed) else None,
                "original": base.at[i, k],
                "fixed": test.at[i, k],
                "max_signed": delta.at[i, k],
                "full_sum_mm": delta[k].sum() if k in FLUX else None,
                "eval_mm_yr": evaluation[k].sum() / years if k in FLUX else None,
            }
        )
    df = shadow - rate
    peak = df.abs().to_numpy().argmax()
    i, j = np.unravel_index(peak, df.shape)
    changed = np.flatnonzero(df.to_numpy())
    start = np.unravel_index(changed[0], df.shape) if len(changed) else None
    res["dates"].append(
        {
            **key,
            "first_date": df.index[start[0]].date() if start else None,
            "first_hour": int(start[1] + 1) if start else None,
            "first_original_mm": rate.iloc[start] if start else None,
            "first_fixed_mm": shadow.iloc[start] if start else None,
            "date": df.index[i].date() if df.iloc[i, j] != 0 else None,
            "hour": j + 1 if df.iloc[i, j] != 0 else None,
            "original_mm": rate.iloc[i, j],
            "fixed_mm": shadow.iloc[i, j],
            "max_signed_mm": df.iloc[i, j],
            "shifted_peak_days": int(
                ((test.hour != base.hour) & (test.peak > 0) & (base.peak > 0)).sum()
            ),
        }
    )


def tables(root, cases):
    out = root / "tables"
    out.mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(study, [(root, *case) for case in cases]))
    for key in sorted(set().union(*results)):
        pd.DataFrame([r for data in results for r in data.get(key, [])]).to_csv(
            out / (key + ".csv"), index=False, float_format="%.12g"
        )


if __name__ == "__main__":
    tables(Path(sys.argv[1]).resolve(), CASES)
