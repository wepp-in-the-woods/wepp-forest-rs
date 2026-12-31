"""Manual independent checks against the pinned station records and full outputs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import ARMS, CASES, HERE, table


def check(source, folder):
    def read(name):
        return pd.read_csv(HERE / (name + ".csv"))

    raw = table(source / "774240.tab")
    meters = table(source / "774238.tab")
    daily = table(source / "774237.tab")
    reference = pd.read_parquet(folder / "hourly.parquet")
    assert len(reference) == 103968 and len(raw) - len(reference) == 27
    np.testing.assert_allclose(
        reference[["rain", "snow"]], 3600 * raw.loc[reference.index].iloc[:, 3:5]
    )
    # Invert the dew-point computation through mixing ratio rather than specific humidity.
    vapor = 6.11 * np.exp(17.3 * reference.dew / (237.3 + reference.dew))
    mixing = 0.622 * vapor / (reference.pressure - vapor)
    np.testing.assert_allclose(
        mixing / (1 + mixing) * 1000, raw.loc[reference.index].iloc[:, 1]
    )
    for k, i, j, factor in [("q1", 2, 9, 24), ("q5", 3, 8, 25)]:
        np.testing.assert_allclose(
            reference[k], meters.iloc[:, i].reindex(reference.index) / factor, atol=1e-9
        )
        total = reference[k].resample("D").sum(min_count=24).dropna()
        listed = daily.iloc[:, j].reindex(total.index).dropna()
        np.testing.assert_allclose(total.loc[listed.index], listed, atol=1e-8)
    for case in CASES:
        x = pd.read_parquet(folder / (case + ".parquet"))
        pd.testing.assert_frame_equal(
            x[["p", "rain", "snow", "air", "rad", "manual", "q1", "q5"]],
            reference[["p", "rain", "snow", "air", "rad", "manual", "q1", "q5"]],
        )
        for _, block in x.groupby("season"):
            for a in ARMS:
                # Cumulative net input with no resets during the observed winter.
                np.testing.assert_allclose(
                    (block.p - block[a + "_out"]).cumsum(),
                    block[a + "_swe"],
                    atol=1e-10,
                    rtol=0,
                )
                assert block[a + "_swe"].iloc[-1] == 0
        assert x.loc[x.mid < 0, "gate_melt"].eq(0).all()
        if case == "reflection":
            assert x.loc[x.alpha.eq(0.5), "q0"].equals(
                reference.loc[x.alpha.eq(0.5), "q0"]
            )
    b = read("balance")
    assert len(b) == 18 * len(CASES) * len(ARMS) * 2
    assert b[b["mode"] == "D"].residual.abs().max() < 1e-9
    assert b[b["mode"] == "S"].residual.abs().max() < 0.001
    assert read("paired").maximum.max() < 0.001
    survey = read("survey_intervals")
    assert survey[survey.source.isin(ARMS)].residual.abs().max() < 1e-9
    assert len(survey) == (297 - 18) * 6 * 3
    ev = read("events")
    assert len(ev) == 308 * 18
    assert ev.groupby("start").opening_swe.min().gt(0).sum() == 161
    assert (
        ev.groupby("start").first_hour.count().eq(18)
        & ~ev.groupby("start").ongoing.any()
    ).sum() == 97
    np.testing.assert_allclose(
        ev.query("case=='hourly' and start=='2005-12-31 01:00:00'").volume[:2],
        [31.8, 37.0],
    )
    assert reference.loc["2006-03-24 12", "manual"] == 425
    print("Checked clocks, weather, instruments, water, matched events and precision.")


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
