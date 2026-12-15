"""Reconstruct published coefficients and event results independently."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
d = pd.read_csv(root / "daily.csv", index_col="date", parse_dates=["date"])
k = pd.read_csv(root / "coefficients.csv")
s = pd.read_csv(root / "scores.csv")
ev = pd.read_csv(root / "events.csv", parse_dates=["start", "end"])
assert d.index.equals(pd.date_range("1980", "1992-12-31"))
assert len(s) == 22 and len(ev) == 396 and len(k) == 306
for name in s.trial.unique():
    mean = k[name] @ k.length_m / k.length_m.sum()
    if name.startswith("control_") or name == "uniform":
        assert k[name].nunique() == 1
        if name == "uniform":
            assert k[name].iat[0] == 19
    else:
        family, size = name.split("_")
        x = k.strahler_order if family == "order" else np.log(k.fixed_areaup_m2)
        scaled = (x - x.min()) / (x.max() - x.min())
        if size == "anchored":
            expected = 19 * (50 / 19) ** scaled
            target = k["control_" + family].iloc[0]
        else:
            target = 19
            relative = np.exp(
                scaled * np.log(10) * {"half": 0.5, "full": 1, "quarter": 0.25}[size]
            )
            expected = relative * target * k.length_m.sum() / (relative @ k.length_m)
        np.testing.assert_allclose(k[name], expected, rtol=1e-13, atol=0)
        np.testing.assert_allclose(mean, target, rtol=1e-13, atol=0)
    for r in s[s.trial == name].itertuples():
        a = d.loc["1982":"1985"] if r.period == "fit" else d.loc["1986":"1992-09-29"]
        observed = a[a.event > 0].groupby("event").obs_kg.sum()
        sim = a[a.event > 0].groupby("event")[name].sum()
        rows = ev[(ev.trial == name) & (ev.period == r.period)].set_index("event")
        assert rows.index.equals(sim.index)
        np.testing.assert_allclose(sim, rows.export_kg, rtol=2e-11, atol=0)
        assert (sim / observed).between(0.5, 1.5).equals(rows.hit)
        assert rows.hit.sum() == r.hits
        np.testing.assert_allclose(
            np.median(abs(np.log(sim / observed))), r.median_abs_log, rtol=2e-11
        )
        np.testing.assert_allclose(
            sim.loc[observed.nlargest(2).index].sum(), r.largest_two_kg, rtol=2e-11
        )
        np.testing.assert_allclose(
            a.loc[a.no_surface_outside_events, name].sum(), r.quiet_kg, rtol=2e-11
        )
        np.testing.assert_allclose(
            [sim.sum(), observed.sum(), a[name].sum()],
            [r.event_kg, r.obs_event_kg, r.all_kg],
            rtol=2e-11,
            atol=0,
        )
        if r.period == "test":
            np.testing.assert_allclose(
                a.loc[a.group == "no_runoff", name].sum(),
                r.quiet_kg,
                rtol=2e-11,
                atol=0,
            )
winner = (
    s[s.period == "fit"]
    .sort_values(["hits", "median_abs_log"], ascending=[False, True])
    .iloc[0]
    .trial
)
assert s.selected.equals(s.trial.eq(winner))
print(
    "Verified 306 coefficient assignments per trial, 396 event records and 22 period summaries"
)

# Compare the two 1986 floods separately so offsetting errors cannot hide a loss.
contrasts = pd.read_csv(root / "contrasts.csv")
assert len(contrasts) == 20
for c in contrasts.itertuples():
    q = s[s.period == c.period].set_index("trial")
    a, b = q.loc[c.trial], q.loc[c.control]
    np.testing.assert_allclose(
        [c.quiet_change_pct, c.floods_change_pct],
        [
            100 * (a.quiet_kg / b.quiet_kg - 1),
            100 * (a.largest_two_kg / b.largest_two_kg - 1),
        ],
        atol=2e-9,
        rtol=0,
    )
    assert a.hits - b.hits == c.hits_change
    assert c.meets_goal == (
        (abs(a.quiet_kg - a.obs_quiet_kg) < abs(b.quiet_kg - b.obs_quiet_kg))
        and a.largest_two_kg >= b.largest_two_kg
        and c.hits_change >= 0
    )
validation = ev[ev.period == "test"]
hits = validation.pivot(index="event", columns="trial", values="hit")
assert hits.drop(columns="uniform").nunique(axis=1).eq(1).all()
floods = validation[validation.trial == "uniform"].nlargest(2, "obs_kg").event
flood_mass = validation[validation.event.isin(floods)].pivot(
    index="event", columns="trial", values="export_kg"
)
assert flood_mass.drop(columns="uniform").lt(flood_mass.uniform, axis=0).all().all()
print("Verified paired contrasts and individual flood responses.")
