"""Reproduce the 261010 selection rules and compare each trial on its original keys."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import design

KEYS = ["scenario", "hill", "year", "day", "ofe"]
# Model name, conversion from internal to plot units, control floor in native units.
METRICS = {
    "q": ("runoff_mm", 1000, 1e-5),
    "sed": ("sediment_kg_m", 1, None),
    "peak": ("peak_mm_h", 3.6e6, 1e-7),
}
MODELS = ["forest", "rust"]
LIMITS = {"q": [0.008, 200], "peak": [0.3, 800]}


def save(work, name, records):
    pd.DataFrame(records).to_csv(
        work / f"{name}.csv", index=False, float_format="%.12g"
    )


def compare_events(work, data):
    rows = []
    extreme = []
    cases = []
    for key, (label, scale, _) in {
        **METRICS,
        "ret": ("return_mm", 1000, None),
        "fine": ("element_kg_m", 1, None),
    }.items():
        x = data["forest_" + key if key != "fine" else "forest_element"] * scale
        y = data["rust_" + key if key != "fine" else "rust_raw"] * scale
        delta = y - x
        loc = delta.abs().idxmax()
        where = data.loc[loc, [*KEYS, "case"]].to_dict()
        how = "max" if key == "peak" else "sum"
        rows.append(
            {
                "metric": label,
                "matched": delta.count(),
                "forest_only": (x.notna() & y.isna()).sum(),
                "rust_only": (x.isna() & y.notna()).sum(),
                "forest": x.agg(how),
                "rust": y.agg(how),
                "stat": how,
                "mean_abs": delta.abs().mean(),
                "max_abs": delta.abs().max(),
                **where,
                "forest_at_max": x[loc],
                "rust_at_max": y[loc],
            }
        )
        top = (
            delta.abs().nlargest(10).index
            if key != "sed"
            else delta[delta.abs() > 0].index
        )
        frame = data.loc[top, [*KEYS, "case"]].copy()
        frame["metric"] = label
        frame["forest"] = x[top]
        frame["rust"] = y[top]
        frame["difference"] = delta[top]
        extreme.append(frame)
        if key in METRICS:
            grouped = (
                data[["scenario", "hill", "case"]]
                .assign(forest=x, rust=y, error=delta.abs())
                .groupby(["scenario", "hill", "case"])
            )
            part = grouped.agg({"forest": how, "rust": how, "error": "max"})
            part["metric"] = label
            part["events"] = grouped.size()
            part["stat"] = how
            cases.append(part.reset_index())
    save(work, "parity", rows)
    save(work, "largest", pd.concat(extreme))
    save(work, "case-results", pd.concat(cases))


def pairs(data, trials):
    control = data.loc[data.case.eq("baseline")].drop(columns="case")
    mutations = data.loc[~data.case.eq("baseline")]
    assert not control.duplicated(KEYS).any()
    assert not mutations.duplicated([*KEYS, "case"]).any()
    right = pd.DataFrame(
        [
            {
                "scenario": t["scenario"],
                "hill": t["hillslope_id"],
                "case": key.name,
                "family": t["family"],
                "direction": t["direction"],
                "trial": t["trial_id"],
            }
            for key, t in trials.items()
            if t
        ]
    )
    left = control.merge(right[["scenario", "hill", "case"]], on=["scenario", "hill"])
    records = left.merge(
        mutations,
        on=[*KEYS, "case"],
        how="outer",
        suffixes=("_base", "_mut"),
        validate="one_to_one",
    )
    # Complete trial IDs and directions for events present only after mutation.
    records = records.merge(
        right, on=["scenario", "hill", "case"], validate="many_to_one"
    )
    assert records.trial.nunique() == 1088 and len(records) == records["trial"].count()
    return records


def select(data, model, key):
    _, scale, floor = METRICS[key]
    x, y = (data[f"{model}_{key}_{side}"] for side in ["base", "mut"])
    eligible = (x.gt(0) if floor is None else x.ge(floor)) & y.gt(0)
    frame = data.loc[eligible, [*KEYS, "family", "direction", "trial"]].copy()
    frame["x"] = x[eligible] * scale
    frame["y"] = y[eligible] * scale
    frame["has_return"] = (
        data.loc[eligible, [f"{model}_ret_base", f"{model}_ret_mut"]].gt(0).any(axis=1)
    )
    frame["ratio"] = frame.y / frame.x
    return frame


def limits(frame, key):
    if key in LIMITS:
        return LIMITS[key]
    vals = frame[["x", "y"]].to_numpy()
    return [
        10.0 ** np.floor(np.log10(vals.min())),
        10.0 ** np.ceil(np.log10(vals.max())),
    ]


def beyond(frame, n):
    return (frame.ratio < 1 / n) | (frame.ratio > n)


def counts(f, bounds):
    return {
        "n": len(f),
        "outside_2x": beyond(f, 2).sum(),
        "outside_5x": beyond(f, 5).sum(),
        "outside_axis_limits": (
            (f[["x", "y"]] < bounds[0]) | (f[["x", "y"]] > bounds[1])
        )
        .any(axis=1)
        .sum(),
        "return_2x": (beyond(f, 2) & f.has_return).sum(),
    }


def analyze(work, ledger):
    summary = []
    comparison = []
    changes = []
    by_trial = []
    present = []
    for model in MODELS:
        for k in ["q", "sed"]:
            x, y = (ledger[f"{model}_{k}_{side}"] for side in ["base", "mut"])
            a, b = (x.notna(), y.notna()) if k == "q" else (x.gt(0), y.gt(0))
            present.append(
                {
                    "model": model,
                    "metric": "events" if k == "q" else "positive_sediment",
                    "both": (a & b).sum(),
                    "base_only": (a & ~b).sum(),
                    "mutant_only": (~a & b).sum(),
                    "either": (a | b).sum(),
                }
            )
    for k, (label, _, _) in METRICS.items():
        frames = {}
        for model in MODELS:
            f = select(ledger, model, k)
            bounds = limits(f, k)
            frames[model] = f
            summary.append({"model": model, "metric": label, **counts(f, bounds)})
            for (scenario, family, direction), block in f.groupby(
                ["scenario", "family", "direction"]
            ):
                by_trial.append(
                    {
                        "model": model,
                        "metric": label,
                        "scenario": scenario,
                        "family": family,
                        "direction": direction,
                        **counts(block, bounds),
                    }
                )
        a, b = frames.values()
        both = a.index.intersection(b.index)
        x, y = a.loc[both], b.loc[both]
        dx = x.y - x.x
        dy = y.y - y.x
        difference = dy - dx
        opposite = dx * dy < 0
        one_tie = dx.eq(0) != dy.eq(0)
        changed = opposite | one_tie
        detail = ledger.loc[changed.index[changed], [*KEYS, "case"]].copy()
        detail["metric"] = label
        detail["forest_change"] = dx
        detail["rust_change"] = dy
        detail["opposite"] = opposite
        changes.append(detail)
        loc = difference.abs().idxmax()
        comparison.append(
            {
                "metric": label,
                "common": len(both),
                "forest_only": len(a) - len(both),
                "rust_only": len(b) - len(both),
                "different_2x": (
                    (x.ratio.gt(2) != y.ratio.gt(2))
                    | (x.ratio.lt(0.5) != y.ratio.lt(0.5))
                ).sum(),
                "different_5x": (
                    (x.ratio.gt(5) != y.ratio.gt(5))
                    | (x.ratio.lt(0.2) != y.ratio.lt(0.2))
                ).sum(),
                "opposite": opposite.sum(),
                "one_tie": one_tie.sum(),
                "both_tie": (dx.eq(0) & dy.eq(0)).sum(),
                "return_disagreement": (x.has_return != y.has_return).sum(),
                "max_response_gap": difference.abs().max(),
                **ledger.loc[loc, [*KEYS, "case"]].to_dict(),
                "forest_base": x.x[loc],
                "forest_mut": x.y[loc],
                "rust_base": y.x[loc],
                "rust_mut": y.y[loc],
            }
        )
    save(work, "directions", pd.concat(changes))
    save(work, "counts", summary)
    save(work, "strata", by_trial)
    save(work, "responses", comparison)
    save(work, "presence", present)


if __name__ == "__main__":
    ref, work = [Path(a) for a in sys.argv[1:]]
    data = pd.read_parquet(work / "events.parquet")
    compare_events(work, data)
    ledger = pairs(data, design(ref))
    ledger.to_parquet(work / "pairs.parquet", compression="zstd", index=False)
    analyze(work, ledger)
