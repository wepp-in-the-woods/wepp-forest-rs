"""Reconcile the three D6 continuous histories. Run from repository root."""

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(os.environ["STUDY"])
results = Path(__file__).resolve().parent / "results"
sys.path.insert(0, "docs/work-packages/20261229_rock_outcrop/r4")
from observations import DAY, MM, bias, daily_scores, fit, flood_scores, observations

masks = {
    "Autumn": [10, 11],
    "October": [10],
    "November": [11],
    "Spring": [3, 4, 5],
    "All seasons": list(range(1, 13)),
}
models = ["10_1", "30_1", "30_3"]


def save(frame, name):
    if not isinstance(frame, pd.DataFrame):
        frame = pd.DataFrame(frame)
    frame.to_csv(results / (name + ".csv"), index=False, float_format="%.12g")


def read(model, name):
    return pd.read_csv(ROOT / model / (name + ".csv"))


def output(m):
    daily = pd.read_csv(
        ROOT / m / "T-daily.csv.gz", parse_dates=["date"], index_col="date"
    )
    event = read(m, "T-floods").set_index("date")
    event.index = pd.to_datetime(event.index)
    return daily, event


def metric_change(years, weight, x, y, name, kind, ref, arm, subset):
    def total(ts):
        return ts.groupby(ts.index.year).sum().reindex(years, fill_value=0).to_numpy()

    a, b = total(x), total(y)
    den = weight @ b
    samples = (weight @ a)[den > 0] / den[den > 0]
    return {
        "ref": ref,
        "arm": arm,
        "group": subset,
        "measure": name,
        "units": kind,
        "delta": a.sum() / b.sum(),
        "low": np.quantile(samples, 0.025),
        "high": np.quantile(samples, 0.975),
    }


def compare():
    assert len({(ROOT / m).resolve() for m in models}) == 3
    obs, events = observations()
    daily = {}
    floods = {}
    summary = []
    aggregate = []
    stages = []
    uncertainty = []
    extreme = []
    match = []
    annual = []
    audits = []
    seasonal = []
    monthly = []
    days = []
    years = np.arange(1982, 2004)
    w = np.random.default_rng(20261226).multinomial(
        len(years), np.ones(len(years)) / len(years), size=10000
    )
    for m in models:
        root = ROOT / m
        assert (root / "verified").exists()
        d, f = output(m)
        daily[m], floods[m] = d, f
        assert d.index.equals(obs.index) and f.index.equals(events.index)
        pd.testing.assert_frame_equal(
            d[["obs", "use", "estimated"]],
            obs[["obs", "use", "estimated"]],
            check_dtype=False,
            rtol=1e-10,
            atol=1e-10,
        )
        assert (
            len(d) == 8766
            and d.use.sum() == 7942
            and len(f) == 100
            and f.autumn.sum() == 23
        )
        ev = fit(obs, events, m, d.q)
        for k in ["obs", "same", "lag", "miss", "obs7", "sim7", "sim3", "mae", "shape"]:
            np.testing.assert_allclose(f[k], ev[k], rtol=1e-9, atol=1e-10)
        np.testing.assert_allclose(d.gauge, d.q * DAY * MM, rtol=1e-10)
        np.testing.assert_allclose(
            d.gauge,
            d.surface + d.lateral + d.base + d.spill + d.routing,
            rtol=1e-10,
            atol=1e-8,
        )
        np.testing.assert_allclose(d.P.sum(), daily[models[0]].P.sum(), rtol=1e-11)
        # Profile geometry and retention are fixed. Daily porosity is recomputed
        # during consolidation at f32 precision (soil.rs and parquet.rs).
        ref = daily[models[0]]
        for field in ["depth", "fc", "wp"]:
            np.testing.assert_array_equal(d[field], ref[field])
        np.testing.assert_allclose(
            d.capacity, ref.capacity, rtol=np.finfo(np.float32).eps
        )
        audit = read(m, "audit").iloc[0].to_dict()
        assert (
            audit["days"] == 8766
            and audit["reach_days"] == 371 * 8766
            and audit["without_water"] == 0
        )
        audit.pop("run")
        audits.append(dict(case=m, **audit))
        record = d[d.use].copy()
        s = read(m, "fit").iloc[0].to_dict()
        scores, _low = daily_scores(m, d.q, obs)
        for k in ["nse", "kge", "bias_pct", "summer_pct"]:
            np.testing.assert_allclose(s[k], scores[0][k], rtol=1e-8)
        s.update(
            model=m,
            Nov_pct=bias(
                record.obs[record.index.month == 11], record.q[record.index.month == 11]
            ),
            rmse=np.sqrt(((record.q - record.obs) ** 2).mean()),
            mae=(record.q - record.obs).abs().mean(),
        )
        summary.append(s)
        mon = (
            record.groupby(record.index.month).mean().rename_axis("month").reset_index()
        )
        monthly.extend(mon.assign(model=m).to_dict("records"))
        annual.append(
            dict(model=m, **read(m, "T-annual").drop(columns="year").mean().to_dict())
        )
        for group, months in {
            **masks,
            "Summer": [7, 8, 9],
            "Wet half": [10, 11, 12, 1, 2, 3],
            "Dry half": [4, 5, 6, 7, 8, 9],
        }.items():
            ts = d.loc["1982-10-01":"2002-09-30"]
            assert ts.use.all() and len(ts) == 7305
            groupdays = ts[ts.index.month.isin(months)]
            total = (
                groupdays[
                    [
                        "surface",
                        "lateral",
                        "base",
                        "spill",
                        "routing",
                        "seep",
                        "gauge",
                        "recharge",
                        "ET",
                    ]
                ].sum()
                / 20
            )
            seasonal.append(
                dict(
                    model=m,
                    group=group,
                    obs=groupdays.obs.sum() * DAY * MM / 20,
                    **total.to_dict(),
                )
            )
        for day, row in f.iterrows():
            t = d.loc[row["first"] : row["last"]]
            assert len(t) == 7 and t.use.all()
            np.testing.assert_allclose(t.obs.sum() * DAY * MM, row.obs_mm, rtol=1e-9)
            for k in [
                "surface",
                "lateral",
                "base",
                "spill",
                "routing",
                "gauge",
                "P",
                "ET",
            ]:
                np.testing.assert_allclose(t[k].sum(), row[k], rtol=1e-9, atol=1e-8)
            for j, (date, p) in enumerate(t.iterrows()):
                days.append(
                    dict(
                        model=m,
                        peak_date=day.date(),
                        date=date.date(),
                        offset=j - 3,
                        **{
                            k: p[k]
                            for k in [
                                "obs",
                                "estimated",
                                "q",
                                "surface",
                                "lateral",
                                "base",
                                "spill",
                                "routing",
                                "gauge",
                                "store",
                                "swe",
                                "P",
                                "recharge",
                                "remaining",
                            ]
                        },
                    )
                )
        for group, months in {**masks, "Autumn unflagged": [10, 11]}.items():
            subset = f.index.month.isin(months)
            if group == "Autumn unflagged":
                subset &= f.estimated.eq(0)
            r = f[subset]
            a = floods["10_1"].loc[r.index]
            pattern = next(flood_scores(m, r))
            pattern["group"] = group
            for k in [
                "surface",
                "lateral",
                "base",
                "spill",
                "space",
                "routing",
                "soil_change",
                "P",
                "liquid",
                "ET",
                "recharge",
                "snow_change",
            ]:
                pattern[k] = r[k].mean()
            pattern.update(
                closer_volume=(r.err_mm < a.err_mm).sum(),
                closer_daily=(r.mae < a.mae).sum(),
                closer_peak=((r.same - r.obs).abs() < (a.same - a.obs).abs()).sum(),
                closer_shape=(r["shape"] < a["shape"]).sum(),
            )
            aggregate.append(pattern)
            for i in range(-3, 4):
                t = d.loc[r.index + pd.Timedelta(days=i)]
                stages.append(
                    dict(
                        group=group,
                        offset=i,
                        model=m,
                        **t[
                            [
                                "q",
                                "obs",
                                "surface",
                                "lateral",
                                "base",
                                "spill",
                                "routing",
                                "gauge",
                                "store",
                                "recharge",
                            ]
                        ]
                        .mean()
                        .to_dict(),
                    )
                )
            for b in (
                ["10_1", "30_1"] if m == "30_3" else ["10_1"] if m == "30_1" else []
            ):
                baseline = floods[b].loc[r.index]
                for name, x, y, kind in [
                    ("volume", 100 * (r.gauge - baseline.gauge), r.obs_mm, "pp"),
                    ("peak_date", 100 * (r.same - baseline.same), r.obs, "pp"),
                    ("post_peak", 100 * (r.sim3 - baseline.sim3), r.obs3, "pp"),
                    ("daily_mae", r.mae - baseline.mae, r.mae * 0 + 1, "m3/s"),
                ]:
                    uncertainty.append(
                        metric_change(years, w, x, y, name, kind, b, m, group)
                    )
        match.extend(f.reset_index().assign(model=m).to_dict("records"))
        if m != models[0]:
            for field in [
                "capacity",
                "q",
                "gauge",
                "P",
                "swe",
                "store",
                "ET",
                "surface",
                "lateral",
                "recharge",
                "base",
                "spill",
                "seep",
                "routing",
            ]:
                a = daily["10_1"][field]
                b = d[field]
                diff = b - a
                i = diff.abs().idxmax()
                extreme.append(
                    dict(
                        model=m,
                        term=field,
                        date=i.date(),
                        current=a.loc[i],
                        trial=b.loc[i],
                        difference=diff.loc[i],
                        **(
                            {}
                            if field in ("capacity", "q", "swe", "store")
                            else {"total_current": a.sum(), "total_trial": b.sum()}
                        ),
                    )
                )
    for name, vals in [
        ("scores", summary),
        ("monthly", monthly),
        ("annual", annual),
        ("events", match),
        ("weeks", days),
        ("groups", aggregate),
        ("composite", stages),
        ("paired", uncertainty),
        ("differences", extreme),
        ("audit", audits),
        ("seasons", seasonal),
    ]:
        save(vals, name)
    print(
        pd.DataFrame(summary)[
            [
                "model",
                "nse",
                "kge",
                "bias_pct",
                "Oct_pct",
                "Nov_pct",
                "summer_pct",
                "MAM_rec_q",
                "low_q",
            ]
        ].round(4)
    )
    print(pd.DataFrame(aggregate).query("group=='Autumn'").T)


if __name__ == "__main__":
    compare()
