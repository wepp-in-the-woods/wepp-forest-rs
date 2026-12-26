"""Manual N5 checks for comparability, calendars and daily-to-storm reconciliation."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from score import HERE, S12, cases, masks
from stage import sha


def read(name):
    return pd.read_csv(HERE / (name + ".csv"))


def verify(work):
    audit = read("passes")
    assert len(audit) == 11720
    assert audit.loc[audit.trial, ["basin", "model", "hill"]].values.tolist() == [
        ["blackwood", "D-legacy", 180]
    ]
    skill = read("skill")
    assert not skill.duplicated(["basin", "model", "period", "selection", "step"]).any()
    for mask in masks.itertuples():
        ss = skill.query(
            'period==@mask.period and selection==@mask.selection and step=="day"'
        )
        assert (
            len(ss) == 8 + (mask.basin == "blackwood") and (ss.n == mask.eligible).all()
        )
    original = pd.read_csv(S12 / "scores.csv")
    fields = ["nse", "kge", "sd_ratio", "bias_pct", "rmse_m3_s"]
    np.testing.assert_allclose(
        skill.query('step=="day" and model=="F" and selection=="all"')[fields],
        original.query('period=="daily" and model=="F"')[fields],
        rtol=1e-8,
    )
    storms = read("storms")
    assert len(storms) == 8 * 480
    assert len(read("retention")) == 8 * 5
    assert len(read("blocks_summary")) == 40
    assert len(read("account")) == 16
    assert len(read("differences")) == 176
    assert len(read("seasonal_water")) == 96
    for basin, count in [("blackwood", 601), ("cedar", 864)]:
        q = read(basin).set_index("date")
        for mode in "DS":
            for name in cases:
                key = mode + "-" + name
                case = work / basin / key
                hills = audit.query("basin==@basin and model==@key")
                assert np.array_equal(hills.hill, np.arange(1, count + 1))
                dest = case / "retry" if hills.trial.any() else case
                if basin == "blackwood":
                    for field in ["interchange/chanwb.parquet", "sediment_budget.csv"]:
                        assert sha(dest / "out" / field) == sha(
                            dest / "blocks" / field
                        ), case
                    v = storms[storms.model == key]
                    for day, t in v.groupby(v.start.str[:10]):
                        assert len(t) == 48
                        np.testing.assert_allclose(
                            t.sim.mean(), q.at[day, key], rtol=np.finfo("f4").eps
                        )
                assert (hills.area > 0).all()
                if mode == "D":
                    assert np.isfinite(hills.filter(regex="_peak$|_drift$")).all().all()
                a = pd.read_parquet(case / "land.parquet")
                annual = a.precip.sum() + a.pending.iloc[-1]
                if name == "legacy":
                    control = annual
                # Two independent binary32 publications of the received depths.
                np.testing.assert_allclose(annual, control, rtol=np.finfo("f4").eps)
    print(
        "Verified 16 histories, 11,720 passes, masks, reference scores and 3,840 storm blocks."
    )


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
