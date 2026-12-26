"""Manual independent checks for the four coupled column histories."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from simulate import FREEZE, REFS, REPLAY, ROOT, SIGMA, TRIALS, F

# isort: split
from compare import complete
from replay import SOURCES, check, table


def read(name):
    return pd.read_csv(ROOT / (name + ".csv"))


def verify(source, work):
    for name, (_, sha) in SOURCES.items():
        if name.endswith(".tab"):
            check(source / name, sha)
    w = pd.read_parquet(work / "observed.parquet")
    obs = table(source / "774238.tab").reindex(w.index)
    met = table(source / "774240.tab").loc[w.index]
    np.testing.assert_allclose(w[["rain", "snow"]], 3600 * met.iloc[:, 3:5])
    np.testing.assert_allclose(w.sw, met.iloc[:, 6] + met.iloc[:, 7])
    np.testing.assert_allclose(w.lw, met.iloc[:, 5])
    np.testing.assert_allclose(w.albedo, obs.iloc[:, 7])
    np.testing.assert_allclose(w.depth, obs.iloc[:, 0])
    np.testing.assert_allclose(w.q5, obs.iloc[:, 3] / 25)
    np.testing.assert_allclose(w.q1, obs.iloc[:, 2] / 24)
    assert w.manual.count() == 297 and complete(w).sum() == 58440
    runs = {k: pd.read_parquet(work / (k + ".parquet")) for k in TRIALS}
    base = runs["control"]
    # Weather substitutions affect separate intercepts. The derivative
    # changes only on replacement of longwave. No change in rain enthalpy.
    solar = 0.514029452 * w.sw
    used = (obs.iloc[:, 0] > 0) & obs.iloc[:, 7].notna()
    assert used.sum() == 21561
    net_sw = w.sw * (1 - obs.iloc[:, 7])
    net_lw = w.lw - SIGMA * FREEZE**4
    ds = (net_sw - solar).where(used, 0)
    dl = net_lw - 4.410604166666666 * w.air + 82.33127777777779 * (1 - w.cloud)
    for key, a in runs.items():
        sw = key in ["solar", "both"]
        lw = key in ["longwave", "both"]
        np.testing.assert_allclose(
            (a.q0 - base.q0) * F, (ds if sw else 0) + (dl if lw else 0), atol=1e-11
        )
        np.testing.assert_allclose(
            (a.k - base.k) * F,
            (4 * SIGMA * FREEZE**3 - 4.410604166666666) if lw else 0,
            atol=1e-11,
        )
        np.testing.assert_array_equal(a.rain_heat, base.rain_heat)
        np.testing.assert_allclose(
            a.flux_solar,
            (net_sw.where(used, solar) if sw else solar) * a.flux_hours / F,
            atol=1e-12,
        )
        if lw:
            assert a.flux_tangent_error.min() >= -1e-12
        np.testing.assert_allclose(
            (w.p - a.out).groupby(w.season).cumsum(), a.swe, atol=1e-10, rtol=0
        )
        assert a.loc[a.out.gt(0), "temp"].eq(0).all()
        # All daily and event scores retain zeros on a modeled bare plot.
        rec = (
            read("flow")
            .query('case==@key and reference=="q5" and sample=="snow"')
            .iloc[0]
        )
        np.testing.assert_allclose((w.q5 - a.out).abs()[complete(w)].mean(), rec.mae)
    previous = pd.read_csv(REPLAY / "events.csv")
    for ref, old in [("q1", "q1"), ("q5", "q5"), ("control", "bulk")]:
        now = read("events").query("source==@ref")
        then = previous.query("case=='hourly' and source==@old")
        assert len(now) == 308
        assert now.start.tolist() == then.start.tolist()
        np.testing.assert_allclose(
            now[["peak", "tail", "volume", "centroid"]],
            then[["peak", "tail", "volume", "centroid"]],
            rtol=1e-8,
        )
    # Check whether nonlinearity explains the storm peak discrepancy.
    windows = read("events").query("source=='q5'")
    for name in ("longwave", "lw0625", "both", "both0625"):
        out = pd.read_parquet(work / (name + ".parquet"), columns=["out"]).out
        peaks = [out.loc[e.start : e.end].max() for e in windows.itertuples()]
        if name in TRIALS:
            reference = read("storms").query(
                "case==@name and sample=='all' and reference=='q5' and metric=='peak'"
            )
            np.testing.assert_allclose(np.mean(peaks), reference.simulated.item())
        print(name, "mean storm peak (mm/h)", np.mean(peaks))
    b = read("balance")
    assert len(b) == 18 * (len(TRIALS) * 2 + len(REFS))
    assert b.query("mode=='D'").water_residual.abs().max() < 1e-9
    p = read("pits")
    np.testing.assert_allclose(p.release - p.inferred, p.drift, atol=1e-7)
    np.testing.assert_allclose(p.solar + p.longwave + p.wind, p.heat, atol=1e-7)
    a = read("dawns")
    np.testing.assert_allclose(a["melt"], a.out, atol=1e-9)
    num = read("numerics")
    assert (
        num.query("comparison=='coarse_vs_fine' and field=='swe'").maximum.max() < 0.01
    )
    assert len(read("surveys")) == 297 and len(p) == 279 * 4
    print(
        "Pinned fields, heat terms, cumulative balances, event clocks and convergence OK"
    )


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
