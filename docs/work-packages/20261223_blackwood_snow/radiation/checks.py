"""Manual numerical and observational cross-checks on the two archived histories."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from heat import CASES, FREEZE, REPLAY, ROOT, SIGMA, F
from replay import SOURCES, check, table


def quadrature(x):
    # Evaluate emitted energy independently at Gaussian nodes. After
    # exp(-t/tau) has fallen to roundoff the equilibrium value suffices.
    u = x.ice0 + x.snow + x.rain
    heat_capacity = u * (2100 / 333400)
    time = heat_capacity / x.k
    initial_heat = (
        x.ice0 * x.bulk_temp.shift(fill_value=0) * 2100 / 333400
        + x.snow * x.air.astype("float32").astype(float).clip(upper=0) * 2100 / 333400
        + x.rain
        + x.rain_heat
    )
    t0 = initial_heat.clip(upper=0) / heat_capacity.where(u > 0, 1)
    eq = x.q0 / x.k
    cold = x.bulk_cold_h
    stop = cold.clip(upper=-np.log(np.finfo(float).eps) * time)
    emitted = (x.h - cold) * SIGMA * FREEZE**4 + (cold - stop) * SIGMA * (
        FREEZE + eq
    ) ** 4
    nodes, weights = np.polynomial.legendre.leggauss(48)
    for node, weight in zip(nodes, weights, strict=True):
        temp = eq + (t0 - eq) * np.exp(-stop * (1 + node) / 2 / time.where(u > 0, 1))
        emitted += 0.5 * weight * stop * SIGMA * (FREEZE + temp) ** 4
    error = (x.lw_station * F - x.lw * x.h + emitted).abs()
    assert error.max() < 1e-9
    return error.max()


def verify(source, work):
    for name, (_, sha) in SOURCES.items():
        if name.endswith(".tab"):
            check(source / name, sha)
    met = table(source / "774240.tab")
    snow = table(source / "774238.tab")
    flux = pd.read_csv(ROOT / "flux.csv")
    np.testing.assert_allclose(
        flux.lw_rmse**2, flux.within_rms**2 + flux.daily_rms**2, rtol=2e-9
    )
    assert flux.groupby("sample").hours.nunique().eq(1).all()
    intervals = pd.read_csv(ROOT / "intervals.csv")
    previous = pd.read_csv(REPLAY / "survey_intervals.csv")
    for case in CASES:
        x = pd.read_parquet(work / (case + ".parquet"))
        original = met.loc[x.index]
        np.testing.assert_allclose(x.lw, original.iloc[:, 5])
        np.testing.assert_allclose(x.sw, original.iloc[:, 6] + original.iloc[:, 7])
        np.testing.assert_allclose(x.skin, snow.iloc[:, 1].reindex(x.index))
        np.testing.assert_allclose(x.albedo, snow.iloc[:, 7].reindex(x.index))
        assert len(x) == 103968 and x.depth.gt(0).sum() == 66370
        assert (x.low <= x.high).all()
        assert (x.stress_lower <= x.low + 1e-12).all() and (
            x.stress_upper >= x.high - 1e-12
        ).all()
        assert (
            (x.loc[x.h.eq(0), ["lw_station", "lw_gap", "low", "high"]] == 0).all().all()
        )
        assert (
            x.loc[x.sw.eq(0), ["absorbed", "solar", "sw_low", "sw_high"]]
            .eq(0)
            .all()
            .all()
        )
        assert (x.loc[x.h.gt(0), "degree_h"] <= 1e-10).all()
        np.testing.assert_allclose(
            x.bulk_heat, x.wind_in + x.s_in + x.l_in, rtol=0, atol=1e-11
        )
        print(case, "max integral difference, Wh/m²", quadrature(x))
        group = intervals[intervals.case == case]
        ref = previous[(previous.case == case) & (previous.source == "bulk")]
        assert (
            len(group) == len(ref) == 279
            and (group.start.to_numpy() == ref.start.to_numpy()).all()
        )
        np.testing.assert_allclose(group.out, ref.release)
        np.testing.assert_allclose(group.out - group.inferred, group.drift, atol=2e-7)
        np.testing.assert_allclose(group.lw_in - group.lw_ref, group.lw_gap, atol=2e-7)
        m = flux[(flux.case == case) & flux["sample"].eq("night")].iloc[0]
        mask = x.dry & x.sw.eq(0) & x.depth.gt(0)
        assert mask.sum() == m.hours == 18207
        np.testing.assert_allclose(
            m.lw_ref, original.iloc[:, 5][mask].mean() - SIGMA * 273.15**4
        )
        np.testing.assert_allclose(
            m.rad_max, m.lw_bias + (1 - 0.985) * x.lw_ref[mask].clip(lower=0).mean()
        )
    print("Raw observations, decomposition, pit intervals and uncertainty bounds OK")


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
