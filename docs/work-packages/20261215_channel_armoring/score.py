"""Reconcile complete trials, select on training windows and score transfer."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from cases import ALPHAS, SITES, label
from data import daily, groups, unmatched
from fit import refit, restore
from sweep import controls, execute


def error(ratios):
    ratios = np.asarray(ratios)
    x = np.full(len(ratios), np.inf)
    np.log(ratios, out=x, where=ratios > 0)
    return np.median(abs(x))


def evaluate(work, site, case, family, alpha, k):
    d = daily(work, site, case)
    ref = refs[site]
    assert d[["surface", "local", "hill", "volume", "peak"]].equals(
        ref[["surface", "local", "hill", "volume", "peak"]]
    )
    change = (d.sim - ref.sim).abs().idxmax()
    key = {
        "site": site,
        "case": case,
        "family": family,
        "alpha": alpha,
        "k_multiplier": k,
    }
    checks.append(
        dict(
            **key,
            total_m3=d.volume.sum(),
            hill_kg=d.hill.sum(),
            det_kg=d.det.sum(),
            dep_kg=d.dep.sum(),
            export_kg=d.sim.sum(),
            max_date=change.date(),
            ref_day_kg=ref.loc[change, "sim"],
            trial_day_kg=d.loc[change, "sim"],
            residual_kg=d.residual.sum(),
            max_residual_kg=d.residual.abs().max(),
            max_class_error_kg=d.class_error.max(),
            **{f"c{i}_kg": d[f"c{i}"].sum() for i in range(1, 6)},
        )
    )
    redetect = unmatched(d)
    for period in ["fit", "test"]:
        m = d.period.eq(period)
        t = d[m & (d.event > 0)]
        e = t.groupby("event")[["obs_sed", "sim"]].sum()
        ratio = e.sim / e.obs_sed
        for i, s in t.groupby("event"):
            events.append(
                dict(
                    **key,
                    period=period,
                    event=i,
                    start=s.index[0].date(),
                    end=s.index[-1].date(),
                    obs_kg=s.obs_sed.sum(),
                    sim_kg=s.sim.sum(),
                    hills_kg=s.hill.sum(),
                    det_kg=s.det.sum(),
                    dep_kg=s.dep.sum(),
                    ratio=ratio[i],
                    hit=0.5 <= ratio[i] <= 1.5,
                )
            )
        row = dict(
            **key,
            period=period,
            hits=ratio.between(0.5, 1.5).sum(),
            low=(ratio < 0.5).sum(),
            high=(ratio > 1.5).sum(),
            med_log=error(ratio),
        )
        for name, mask in {"all": m, **masks[site, period]}.items():
            if name in ("low", "high", "hits"):
                continue
            row[name + "_obs_kg"] = d.obs_sed[mask].sum()
            row[name + "_sim_kg"] = d.sim[mask].sum()
        if period == "test":
            row["redetected"] = len(redetect)
            row["redetected_sim_kg"] = sum(d.sim.loc[idx].sum() for idx in redetect)
        scores.append(row)
    for year, s in d.groupby(d.index.year):
        annual.append(
            {
                "site": site,
                "case": case,
                "year": year,
                "days": len(s),
                "volume_m3": s.volume.sum(),
                "export_kg": s.sim.sum(),
                "obs_days": s.obs_sed.count(),
                "obs_kg": s.obs_sed.sum(min_count=1),
                "paired_kg": s.sim[s.obs_sed.notna()].sum(min_count=1),
            }
        )


work = Path(sys.argv[1]).resolve()
report = work / "report"
proposals = pd.read_csv(report / "proposals.csv")
refs = {s: daily(work, s, label(0)) for s in SITES}
masks = {(s, t): groups(refs[s], t) for s in SITES for t in ["fit", "test"]}
scores, checks, events, annual = [], [], [], []
for site in SITES:
    for a in ALPHAS:
        evaluate(work, site, label(a), "fixed", a, 1)
    for case, (_, k, _) in controls(site).items():
        evaluate(work, site, case, "control", 0, k)
    for r in proposals[proposals.site == site].itertuples():
        evaluate(work, site, refit(r.alpha), "refit", r.alpha, r.fit_k)
        if r.alpha in [1, 4, 16]:
            evaluate(work, site, restore(r.alpha), "restore", r.alpha, r.restore_k)


def save(rows, name):
    pd.DataFrame(rows).to_csv(
        report / (name + ".csv"), index=False, float_format="%.12g"
    )


s = pd.DataFrame(scores)
train = s[s.period == "fit"]
jobs = []
cross = []
for source, target in [("black", "bull"), ("bull", "black")]:
    for family in ["fixed", "refit"]:
        chosen = (
            train[(train.site == source) & (train.family == family)]
            .sort_values(["hits", "med_log", "alpha"], ascending=[False, True, True])
            .iloc[0]
        )
        print(
            "trained",
            source,
            family,
            chosen["case"],
            chosen.hits,
            chosen.med_log,
            flush=True,
        )
        case = chosen["case"]
        if family == "refit":
            case = "from_" + source
            jobs.append((target, case, chosen.alpha, chosen.k_multiplier, 1))
        cross.append((source, target, family, case, chosen["case"]))
if "--transfer" in sys.argv:
    execute(work, jobs)
for site, case, a, k, _ in jobs:
    evaluate(work, site, case, "transfer", a, k)
s = pd.DataFrame(scores)
transfers = []
for source, target, family, case, local in cross:
    for site, name in [(source, local), (target, case)]:
        test = s[(s.site == site) & (s["case"] == name) & (s.period == "test")].iloc[0]
        transfers.append(dict(trained_on=source, selection=family, **test.to_dict()))
for rows, name in [
    (scores, "scores"),
    (checks, "checks"),
    (annual, "annual"),
    (events, "events"),
    (transfers, "transfer"),
]:
    save(rows, name)
