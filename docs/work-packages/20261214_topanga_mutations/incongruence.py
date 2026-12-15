"""Count the original Topanga plot classes and distinguish ties from reversals."""

import sys
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from analyze import KEYS, METRICS, MODELS, save, select


def classify(f):
    # A positive result means the response followed the parameter change.
    return np.sign(f.y - f.x) * np.where(f.direction == "plus", 1, -1)


def groups(f, key):
    yield "overall", "all", f
    for group in ["scenario", "family", "has_return"]:
        for name, sub in f.groupby(group):
            yield group, str(name), sub
    for name, sub in f.groupby(["family", "direction"]):
        yield "mutation", "-".join(name), sub
    for name, sub in f.groupby(["scenario", "family"]):
        yield "scenario_family", "-".join(name), sub
    for name, sub in f.groupby(["scenario", "family", "has_return"]):
        yield "scenario_family_return", f"{name[0]}-{name[1]}-{name[2]}", sub
    for name, sub in f.groupby(["scenario", "family", "direction"]):
        yield "scenario_mutation", "-".join(name), sub
    for name, sub in f.groupby(["family", "has_return"]):
        yield "family_return", f"{name[0]}-{name[1]}", sub
    yield "ratio", "beyond_2x", f.loc[~f.ratio.between(0.5, 2)]
    yield "ratio", "beyond_5x", f.loc[~f.ratio.between(0.2, 5)]
    if key == "peak":
        # Original central-band bins, inclusive lower and exclusive upper bound.
        central = f[f.ratio.between(0.5, 2)]
        bins = [0.3, 1, 3, 10, 30, 100, 300, 800]
        for family, part in central.groupby("family"):
            for lo, hi in pairwise(bins):
                yield (
                    "central_peak_mm_h",
                    f"{family}-{lo}-{hi}",
                    part[part.x.ge(lo) & part.x.lt(hi)],
                )


def summarize(work):
    ledger = pd.read_parquet(work / "pairs.parquet")
    summary = []
    differences = []
    for key, (metric, _, _) in METRICS.items():
        frames = [select(ledger, m, key) for m in MODELS]
        assert frames[0].index.equals(frames[1].index)
        labels = {model: classify(f) for model, f in zip(MODELS, frames)}
        different = labels["forest"].ge(0) != labels["rust"].ge(0)
        detail = ledger.loc[different.index[different], [*KEYS, "case"]].copy()
        detail["metric"] = metric
        for model, f in zip(MODELS, frames):
            detail[model + "_incongruent"] = labels[model].ge(0)
            detail[model + "_change"] = f.y - f.x
            f["class"] = labels[model]
            for group, name, sub in groups(f, key):
                n = len(sub)
                same = int(sub["class"].gt(0).sum())
                ties = int(sub["class"].eq(0).sum())
                inverse = int(sub["class"].lt(0).sum())
                assert same + ties + inverse == n
                magnitude = (sub.loc[sub["class"] >= 0, "ratio"] - 1).abs()
                summary.append(
                    {
                        "model": model,
                        "metric": metric,
                        "group": group,
                        "stratum": name,
                        "eligible": n,
                        "inverse": inverse,
                        "same_direction": same,
                        "ties": ties,
                        "incongruent": same + ties,
                        "percent": 100 * (same + ties) / n if n else None,
                        "median_abs_pct_change_incongruent": 100 * magnitude.median()
                        if len(magnitude)
                        else None,
                        "label_disagreements": different.loc[sub.index].sum(),
                    }
                )
        differences.append(detail)
    save(work, "incongruence", summary)
    save(work, "label-disagreements", pd.concat(differences))


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
