"""Choose K on training data only, then reroute every chosen candidate."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from cases import ALPHAS, SITES, label
from data import daily
from sweep import execute


def choose(d):
    # Search log K over two decades either side of the deck coefficient.
    # Linear net channel contribution is a proposal only. Keep negative or
    # zero predictions as misses. All reported scores use full routing.
    mult = np.geomspace(0.01, 100, 401)
    fit = d[d.period == "fit"]
    e = fit[fit.event > 0].groupby("event")[["obs_sed", "hill", "sim"]].sum()
    model = e.hill.values[:, None] + (e.sim - e.hill).values[:, None] * mult
    ratio = model / e.obs_sed.values[:, None]
    error = np.full_like(ratio, np.inf)
    np.log(ratio, where=ratio > 0, out=error)
    hits = ((ratio >= 0.5) & (ratio <= 1.5)).sum(axis=0)
    med = np.median(np.abs(error), axis=0)
    j = np.lexsort((np.abs(np.log(mult)), med, -hits))[0]
    return mult[j], hits[j], med[j]


def proposals(work):
    rows = []
    for site in SITES:
        baseline = daily(work, site, label(0))
        mask = (baseline.period == "fit") & (baseline.event > 0)
        for a in ALPHAS:
            d = daily(work, site, label(a))
            k, hits, med = choose(d)
            restore = baseline.det[mask].sum() / d.det[mask].sum()
            rows.append(
                {
                    "site": site,
                    "alpha": a,
                    "fit_k": k,
                    "proposal_hits": hits,
                    "proposal_log": med,
                    "restore_k": restore,
                }
            )
    return pd.DataFrame(rows)


def refit(a):
    return f"fit{a:g}"


def restore(a):
    return f"restore{a:g}"


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    p = proposals(work)
    print(p.to_string(index=False), flush=True)
    p.to_csv(work / "report/proposals.csv", index=False, float_format="%.16g")
    jobs = [(r.site, refit(r.alpha), r.alpha, r.fit_k, 1) for r in p.itertuples()]
    jobs.extend(
        (r.site, restore(r.alpha), r.alpha, r.restore_k, 1)
        for r in p.itertuples()
        if r.alpha in [1, 4, 16]
    )
    execute(work, jobs)
