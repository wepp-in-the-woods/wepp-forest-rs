"""Evaluate the frozen fit and reproduce the wet/dry split sensitivity."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd
from fit import ROOT, fit, sample

sys.path.insert(0, str(ROOT / "timing"))
from study import constrained, render
from evaluate import probe


def smooth(base, low, high, joins):
    cold = base[:, 1:-1].argmin(1, keepdims=True) + 1
    warm = base[:, 1:-1].argmax(1, keepdims=True) + 1
    assert (cold != warm).all()
    return constrained(base, low, high, (cold, warm), joins)


def reference():
    # Independent projected-gradient solution for the Rust regression test.
    low = np.array([-5.0, -1.0, -7.0])[:, None]
    high = np.array([2.0, 0.0, 5.0])[:, None]
    mid = (low + high) / 2
    latitude = np.radians(39.0)
    decl = 0.409 * np.sin(2 * np.pi * np.arange(1, 4) / 365 - 1.39)
    daylight = 24 * np.arccos(-np.tan(latitude) * np.tan(decl)) / np.pi
    features = np.column_stack(
        [
            high - low,
            np.r_[0.0, -np.diff(mid[:, 0])],
            np.r_[np.diff(mid[:, 0]), 0.0],
            (high - low)[:, 0] * (daylight - 12),
        ]
    )
    return features, mid, low, high


def check(tmp):
    d, y = sample(tmp)
    keep = d.index.year >= 2021
    target = d[keep]
    low, high = y[keep].min(1, keepdims=True), y[keep].max(1, keepdims=True)
    f = target[["range", "previous", "next", "season"]].to_numpy()
    mid = target.mid.to_numpy()[:, None]
    station = target.station.to_numpy()
    joins = (station[:-1] == station[1:]) & (
        np.diff(target.index) == np.timedelta64(1, "D")
    )
    models = {"observed": y[keep]}
    legacy = np.empty_like(models["observed"])
    for s in render.SITES:
        m = station == s
        dates = target.index[m]
        # Supply the preceding complete day for the Forest smoothing state.
        # Use the same complete-day preparation as the solar experiment.
        x, t = render.complete(render.inputs(tmp, s)[0], render.SITES[s])
        first = t.index.to_series().diff().ne(pd.Timedelta(days=1))
        air = probe(
            tmp / "probe",
            [
                np.full(len(t), x.lat.iloc[0]),
                t.index.day_of_year,
                t.tmin,
                t.tmax,
                first,
            ],
        )
        legacy[m] = air[t.index.get_indexer(dates)]
    models["legacy_hrtmp"] = legacy
    for name in ["held_out", "smoothed"]:
        base = np.empty_like(legacy)
        for site in render.SITES if name == "held_out" else [None]:
            train = (d.station != site) if site else np.ones(len(d), dtype=bool)
            for wet in (False, True):
                beta = fit(d[train], y[train], wet).round(12)
                use = (target.wet == wet).to_numpy()
                if site:
                    use = use & (station == site)
                base[use] = mid[use] + f[use] @ beta.T
                if not site:
                    fx, mx, lx, hx = reference()
                    if not wet:
                        example = mx + fx @ beta.T
                    else:
                        example[1:] = (mx + fx @ beta.T)[1:]
                        print(
                            "Test vector",
                            smooth(
                                example.clip(lx, hx), lx, hx, np.ones(2, bool)
                            ).astype("f4"),
                        )
        base = base.clip(low, high)
        if name == "held_out":
            models["split_local3"] = render.localized(base, low, high, 3)
        models[name] = smooth(base, low, high, joins)
    a, obs = render.load(tmp)
    dates = pd.MultiIndex.from_frame(a[["station", "day"]].iloc[::24])
    idx = pd.MultiIndex.from_arrays([station, target.index]).get_indexer(dates)
    assert (idx >= 0).all()
    np.testing.assert_allclose(legacy[idx].ravel(), a.forest, atol=1e-10)
    result = []
    for name, air in models.items():
        hourly = render.estimate(
            tmp / "probe",
            obs,
            obs[["tmin", "tmax", "vpdmin", "vpdmax"]],
            air[idx].astype("f4").astype(float).ravel(),
        )
        for code in ["ALL", *render.SITES]:
            sel = (station != "") if code == "ALL" else station == code
            wet = target.wet.to_numpy()
            x, ref = air[sel], y[keep][sel]
            steps = joins & sel[1:]
            b = hourly if code == "ALL" else hourly[hourly.station == code]
            w = b[b.wet & b.tmpc.between(-3, 5)]
            g = w.dropna(subset=["phase"])
            cross = (ref.min(1) <= 0) & (ref.max(1) > 0)
            result.append(
                dict(
                    method=name,
                    station=code,
                    days=len(x),
                    wet_days=wet[sel].sum(),
                    dry_mae_c=abs(x - ref)[~wet[sel]].mean(),
                    wet_mae_c=abs(x - ref)[wet[sel]].mean(),
                    joins=steps.sum(),
                    jump_c=abs(air[1:, 0] - air[:-1, 23])[steps].mean(),
                    freezing_mae_h=abs((x <= 0).sum(1) - (ref <= 0).sum(1)).mean(),
                    freezing_degree_mae=abs(
                        np.maximum(-x, 0).sum(1) - np.maximum(-ref, 0).sum(1)
                    ).mean(),
                    thawing_degree_mae=abs(
                        np.maximum(x, 0).sum(1) - np.maximum(ref, 0).sum(1)
                    ).mean(),
                    crossing_days=cross.sum(),
                    miss=(cross & ((x.min(1) > 0) | (x.max(1) <= 0))).sum(),
                    transition=len(w),
                    transition_mae_c=abs(w.tmpc - w.air).mean(),
                    reports=len(g),
                    correct=((g.H4_snow >= 0.5) == g.phase).sum(),
                )
            )
    pd.DataFrame(result).to_csv(
        ROOT / "daily/scores.csv", index=False, float_format="%.8g"
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]))
