"""Check the saved scorecards independently against the routed files and input decks."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from cases import SITES
from data import gauge

w = Path(sys.argv[1])
report = w / "report"
checks = pd.read_csv(report / "checks.csv")
scores = pd.read_csv(report / "scores.csv")
events = pd.read_csv(report / "events.csv")
annual = pd.read_csv(report / "annual.csv")
assert len(checks) == 48 and len(scores) == 96 and len(events) == 24 * 65
assert not checks.duplicated(["site", "case"]).any()


def check(actual, reported):
    # CSVs report 12 significant digits. Allow rounding of two reported totals.
    np.testing.assert_allclose(actual, reported, rtol=1e-11, atol=0)


for site, (_, nh, nc, critical) in SITES.items():
    obs = gauge(site)
    reference = pd.read_csv(w / site / "routed/water_events.csv")
    trials = checks[checks.site == site]
    assert len(trials) == 24
    assert trials.total_m3.nunique() == trials.hill_kg.nunique() == 1
    for row in trials.itertuples():
        case = row.case
        if row.family != "fixed":
            deck = w / "decks" / (site + "_" + case) / "runs"
            for ext, first, step, col in (("chn", 12, 10, 1), ("sol", 3, 3, 6)):
                lines = (deck / ("pw0." + ext)).read_text().splitlines()
                params = np.array(
                    [
                        line.split()[col : col + 2]
                        for line in lines[first::step]
                        if line.strip()
                    ],
                    float,
                )
                assert params.shape == (nc, 2)
                check(params[:, 0], row.k_multiplier * 1e-6)
                if case == "gradient":
                    check(
                        [params[:, 1].min(), params[:, 1].max()],
                        [critical, critical * 50 / 19],
                    )
                else:
                    check(params[:, 1], critical * (1.5 if case == "shear" else 1))
        d = pd.read_csv(w / (site + "_" + case) / "water_events.csv")
        assert d[["volume_m3", "peak_m3_s"]].equals(
            reference[["volume_m3", "peak_m3_s"]]
        )
        assert d.element.eq(nh + nc).all()
        sed = d.outlet_sediment_kg.set_axis(obs.index)
        check(sed.sum(), row.export_kg)
        check(sum(getattr(row, f"c{i}_kg") for i in range(1, 6)), row.export_kg)
        years = annual[(annual.site == site) & (annual.case == case)]
        check(sed.groupby(sed.index.year).sum(), years.export_kg)
        for period, n in zip(
            ("fit", "test"), (19, 17) if site == "black" else (14, 15)
        ):
            e = events[
                (events.site == site)
                & (events.case == case)
                & (events.period == period)
            ]
            assert len(e) == n
            loads = np.array([sed.loc[r.start : r.end].sum() for r in e.itertuples()])
            measured = np.array(
                [obs.obs_sed.loc[r.start : r.end].sum() for r in e.itertuples()]
            )
            check(loads, e.sim_kg)
            check(measured, e.obs_kg)
            hits = (loads >= 0.5 * measured) & (loads <= 1.5 * measured)
            np.testing.assert_array_equal(hits, e.hit)
            (score,) = scores[
                (scores.site == site)
                & (scores.case == case)
                & (scores.period == period)
            ].itertuples()
            assert score.hits == hits.sum() and score.hits + score.low + score.high == n
            check(loads.sum(), score.observed_sim_kg)
            check(
                sed[(obs.period == period) & (obs.event == 0)].sum(),
                score.outside_sim_kg,
            )

for row in pd.read_csv(report / "topanga.csv").itertuples():
    case = w / f"{row.site}_a{row.alpha:g}_k1"
    d = pd.read_csv(case / "water_events.csv", float_precision="round_trip")
    m = np.fromfile(str(case) + ".bin", dtype="<f8").reshape(len(d), 14)
    np.testing.assert_array_equal(m[:, 7], d.outlet_sediment_kg)
    np.testing.assert_allclose(
        m[:, 9:].sum(axis=1), d.outlet_sediment_kg, rtol=2e-15, atol=0
    )
    check(d.outlet_sediment_kg.sum(), row.export_kg)
print("Verified routed exports, water, deck overrides and all gauged event scores.")
