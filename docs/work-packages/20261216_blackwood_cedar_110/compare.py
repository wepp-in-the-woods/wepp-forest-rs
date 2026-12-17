"""Compare complete daily histories and profile each calibration on its original dates."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
packages = here.parent
sys.path.insert(0, str(packages / "20261214_cedar_calibration"))
from score import metrics

flow_cases = {
    "black": [
        "old-ref",
        "new-bridge",
        "new-ref",
        "new-u100",
        "new-u105",
        "new-u110",
        "new-u120",
        "new-cold110",
        "new-cold115",
        "new-cold120",
        "new-t05p110",
        "new-t05p115",
        "new-t1p120",
        "new-t15p115",
        "new-t15p120",
        "new-t1p110",
        "new-t2p110",
        "new-t1p115",
        "new-t2p115",
    ],
    "cedar": [
        "old-ref",
        "new-bridge",
        "new-ref",
        "new-rock1250",
        "new-rock625",
        "new-kcb105",
    ],
}
storage = ["new-s01", "new-s1", "new-r01", "new-r1", "new-sr", "new-k25"]
hydro = packages / "20261214_blackwood_hydrology"


def dated(path):
    return pd.read_csv(path, index_col="date", parse_dates=["date"])


def observations(site):
    if site == "black":
        obs = dated(hydro / "observed.csv")[["q", "estimated", "sed"]]
        events = dated(packages / "20261214_sediment_calibration/10336660.csv")
        assert events.index.equals(obs.index)
        obs = obs.join(events[["event", "period"]])
        valid = events.period.notna()
        for var in ["q", "sed"]:
            np.testing.assert_allclose(
                obs.loc[valid, var], events.loc[valid, "obs_" + var], rtol=1e-9
            )
    else:
        obs = dated(packages / "20261214_cedar_calibration/frost/daily.csv")[
            ["Observed", "estimated"]
        ].rename(columns={"Observed": "q"})
        obs.loc["1982":"1994", "period"] = "fit"
        obs.loc["1995":"2003-09-29", "period"] = "test"
    assert obs.index.equals(
        pd.date_range("1980-01-01", ("1992" if site == "black" else "2003") + "-12-31")
    )
    assert (obs.period == "fit").sum() == (1461 if site == "black" else 4748)
    assert (obs.period == "test").sum() == (2464 if site == "black" else 3194)
    return obs


def history(root, site, case, index):
    df = pd.read_csv(
        root / "runs" / site / case / "routed/water_events.csv",
        float_precision="round_trip",
    )
    assert np.array_equal(df.year, index.year) and np.array_equal(
        df.day, index.dayofyear
    ), case
    assert (df.element == (892 if site == "black" else 1235)).all()
    assert np.isfinite(df.values).all() and (df.values >= 0).all()
    df.index = index
    df["q"] = df.volume_m3 / 86400
    return df.rename(columns={"peak_m3_s": "peak", "outlet_sediment_kg": "sed"})[
        ["q", "peak", "sed", "volume_m3"]
    ]


def delta(a, b):
    diff = b - a
    dt = diff.abs().idxmax()
    return {
        "days": len(a),
        "sum_a": a.sum(),
        "sum_b": b.sum(),
        "change_pct": 100 * diff.sum() / a.sum(),
        "abs_change_pct": 100 * diff.abs().sum() / a.sum(),
        "r": a.corr(b),
        "mae": diff.abs().mean(),
        "max_date": dt.date(),
        "a": a.loc[dt],
        "b": b.loc[dt],
        "delta": diff.loc[dt],
    }


def sediment(z, case, part):
    wet = z.event > 0
    grouped = z[wet].groupby("event")
    totals = grouped[["sed", "sim"]].sum() / 1000
    assert len(totals) == (19 if part == "fit" else 17)
    ratio = totals.sim / totals.sed
    assert ratio.gt(0).all()
    outside = z.loc[~wet, ["sed", "sim"]].sum() / 1000
    all_days = z[["sed", "sim"]].sum() / 1000
    largest = totals.sed.nlargest(2).index
    losses = [
        np.abs(np.log(ratio)).median(),
        abs(np.log(all_days.sim / all_days.sed)),
        abs(np.log(outside.sim / outside.sed)),
    ]
    for i, w in grouped:
        events.append(
            {
                "case": case,
                "period": part,
                "event": i,
                "start": w.index.min().date(),
                "end": w.index.max().date(),
                "obs_t": totals.sed[i],
                "sim_t": totals.sim[i],
                "ratio": ratio[i],
            }
        )
    loads.append(
        {
            "case": case,
            "period": part,
            "score": np.mean(losses),
            "hits": ratio.between(0.5, 1.5).sum(),
            "low": (ratio < 0.5).sum(),
            "high": (ratio > 1.5).sum(),
            "median_log": losses[0],
            "obs_t": all_days.sed,
            "sim_t": all_days.sim,
            "obs_top2_t": totals.loc[largest].sed.sum(),
            "top2_t": totals.loc[largest].sim.sum(),
            "obs_other_t": totals.drop(largest).sed.sum(),
            "other_t": totals.drop(largest).sim.sum(),
            "obs_outside_t": outside.sed,
            "outside_t": outside.sim,
        }
    )


def evaluate(site, root):
    obs = observations(site)
    cases = flow_cases[site] + (storage if site == "black" else [])
    runs = {case: history(root, site, case, obs.index) for case in cases}
    for case, df in runs.items():
        if case in storage:
            assert df[["q", "peak"]].equals(runs["new-ref"][["q", "peak"]])
        if site == "black" and case not in storage:
            for row in pd.read_csv(hydro / "observed_peaks.csv").itertuples():
                yr = df.loc[f"{row.year - 1}-10-01" : f"{row.year}-09-30", "peak"]
                peaks.append(
                    {
                        "case": case,
                        "wy": row.year,
                        "observed_date": row.date,
                        "obs_cms": row.obs_peak,
                        "sim_date": yr.idxmax().date(),
                        "sim_cms": yr.max(),
                    }
                )
        for part, w in obs.dropna(subset=["period"]).groupby("period"):
            if site == "black":
                sediment(w.assign(sim=df.sed), case, part)
            if case in storage:
                continue
            x = df.q.loc[w.index]
            assert w.q.notna().all()
            sel = w.estimated.eq(0)
            flow.append(
                dict(
                    site=site,
                    case=case,
                    period=part,
                    **metrics(x, w.q),
                    outlet_t=df.sed.loc[w.index].sum() / 1000,
                    history_t=df.sed.sum() / 1000,
                    measured_kge=metrics(x[sel], w.q[sel])["kge"],
                    obs_max_cms=w.q.max(),
                    obs_max_date=w.q.idxmax().date(),
                )
            )
            for label, months in [
                ("DJF", [12, 1, 2]),
                ("MAM", [3, 4, 5]),
                ("JJA", [6, 7, 8]),
                ("SON", [9, 10, 11]),
            ]:
                idx = w.index[w.index.month.isin(months)]
                seasons.append(
                    dict(
                        site=site,
                        case=case,
                        period=part,
                        season=label,
                        **metrics(x[idx], w.q[idx]),
                    )
                )
            for year in w.index.year.unique():
                idx = w.index[w.index.year != year]
                omit.append(
                    {
                        "site": site,
                        "case": case,
                        "period": part,
                        "omitted": year,
                        "kge": metrics(x[idx], w.q[idx])["kge"],
                    }
                )
    for left, right in [
        ("old-ref", "new-ref"),
        ("old-ref", "new-bridge"),
        ("new-bridge", "new-ref"),
    ]:
        for col in ["volume_m3", "q", "peak", "sed"]:
            entry = delta(runs[left][col], runs[right][col])
            if col in ("peak", "q"):
                del entry["sum_a"], entry["sum_b"], entry["change_pct"]
            differences.append(
                dict(site=site, left=left, right=right, quantity=col, **entry)
            )
    daily = pd.concat({name: r for name, r in runs.items()}, axis=1)
    daily.columns = ["_".join(c) for c in daily.columns]
    obs.join(daily).to_csv(root / f"{site}-daily.csv")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    dest = Path(sys.argv[2])
    dest.mkdir(exist_ok=True, parents=True)
    flow, seasons, loads, events, differences, peaks, omit = [], [], [], [], [], [], []
    for site in flow_cases:
        evaluate(site, root)
    for name, rows in [
        ("flow", flow),
        ("seasons", seasons),
        ("sediment", loads),
        ("events", events),
        ("differences", differences),
        ("peaks", peaks),
        ("omit", omit),
    ]:
        pd.DataFrame(rows).to_csv(
            dest / (name + ".csv"), index=False, float_format="%.11g"
        )
