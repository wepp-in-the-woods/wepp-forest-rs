"""Refine high-scoring hourly neighborhoods and freeze the two SWE fits."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from run import BOUNDS, CONTROLS
from station import observations, sweep

SITES = {848: "Ward Creek", 809: "Tahoe City Cross", 724: "Rubicon", 784: "Palisades"}


def best(t, metric="joint"):
    # Stable ordering after the two efficiencies favors the lower input.
    return t.sort_values(
        [metric, "nse"] if metric != "nse" else ["nse", "kge"],
        ascending=False,
        kind="stable",
    ).iloc[0]


def describe(t, phase, level):
    row = best(t)
    i = t.index.get_loc(row.name)
    return {
        "rule": phase,
        "level": level,
        "n": len(t),
        "value_c": row.name,
        "joint": row.joint,
        "nse": row.nse,
        "kge": row.kge,
        "left_c": t.index[i - 1] if i else None,
        "right_c": t.index[i + 1] if i < len(t) - 1 else None,
        "left_score": t.joint.iloc[i - 1] if i else None,
        "right_score": t.joint.iloc[i + 1] if i < len(t) - 1 else None,
    }


def new_values(t, step):
    # Refine ten distinct local maxima, plus the two individual component maxima.
    q = t.joint
    local = t[
        (q >= q.shift(1, fill_value=-np.inf)) & (q >= q.shift(-1, fill_value=-np.inf))
    ]
    centers = [best(t, k).name for k in ["joint", "nse", "kge"]]
    centers.extend(local.nlargest(10, "joint").index)
    lo, hi = BOUNDS["HP"]
    return sorted(
        {
            round(x + j * step, 7)
            for x in centers
            for j in range(-10, 11)
            if lo <= x + j * step <= hi
        }.difference(t.index)
    )


def fit(a):
    tmp = a.root / "station"
    obs = observations(a.hp / "recheck")
    curves = []
    trace = []
    opts = []
    sensitivity = []

    def evaluate(rule, mode, values):
        return sweep(tmp / "probe", a.archive, obs, rule, mode, a.workers, values)

    for rule in ["HP", "RST"]:
        t = pd.read_csv(tmp / f"{rule}.csv", converters={"value_c": float}).set_index(
            "value_c"
        )
        assert t.index.is_monotonic_increasing and t.index.is_unique
        lo, hi = BOUNDS[rule]
        assert (t.index[0], t.index[-1]) == (lo, hi)
        for step in [0.5, 0.1, 0.01, 0.001]:
            samples = np.linspace(lo, hi, round((hi - lo) / step) + 1).round(5)
            sample = t.reindex(samples, method="ffill")
            trace.append(describe(sample, rule, f"{step:g}"))
        if rule == "HP":
            for step in [0.0001, 0.00001]:
                extra = evaluate(rule, "D", new_values(t, step))
                t = pd.concat([t, extra]).sort_index()
                trace.append(describe(t, rule, f"{step:.5f}"))
        else:
            trace.append(describe(t, rule, "all splits"))
        opt = trace[-1]
        opts.append(opt)
        # Repeat the final bracket and original controls in standard precision.
        values = sorted(
            {
                x
                for x in [opt["left_c"], opt["value_c"], opt["right_c"], CONTROLS[rule]]
                if x is not None
            }
        )
        paired = evaluate(rule, "S", values)
        curves.extend([t, paired])

        def record(label, score, t=t, rule=rule, opt=opt):
            z = best(t.assign(test=score), "test")
            sensitivity.append(
                {
                    "rule": rule,
                    "sample": label,
                    "value_c": z.name,
                    "score": z.test,
                    "score_at_selected": score.loc[opt["value_c"]],
                }
            )

        for metric in ("nse", "kge"):
            record(metric, t[metric])
        for site, label in SITES.items():
            q = (t[f"s{site}_nse"] + t[f"s{site}_kge"]) / 2
            record(label, q)
            record("Without " + label, (4 * t.joint - q) / 3)
        print("Frozen", opt, flush=True)
    pd.concat(curves).to_csv(a.root / "response.csv")
    for key, items in [
        ("sensitivity", sensitivity),
        ("convergence", trace),
        ("optima", opts),
    ]:
        pd.DataFrame(items).to_csv(a.root / f"{key}.csv", index=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ["archive", "root", "hp"]:
        p.add_argument(arg, type=Path)
    p.add_argument("--workers", type=int, default=38)
    fit(p.parse_args())
