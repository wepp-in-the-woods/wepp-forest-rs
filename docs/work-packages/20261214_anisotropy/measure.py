"""Measure outlet response and compare daily histories, including interception."""

import csv
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
from sweep import HERE, MODELS, cases, models, ratios  # isort: split

from closure import budget, native, rust, save
from study import geometry, history, keys


def read(folder, row, model, index, dates, width, lengths):
    source = folder / model
    data = (
        rust(source, index, lengths)
        if model == "rs"
        else native(folder / "trace" / model, source, index)
    )
    hill, _, residual, checks = budget(data, lengths)
    summary, daily = history(source, row, index, width, lengths)
    years = int(row["years"])
    j = abs(residual).argmax()
    if (hill["lateral"] < 0).any():
        raise ValueError(source)
    totals = dict(
        years=years,
        days=len(dates),
        **{k + "_mm": hill[k].sum() for k in ("P", "ET", "deep", "Q", "lateral")},
        lateral_days=np.count_nonzero(hill["lateral"]),
        lateral_mm_yr=hill["lateral"].sum() / years,
        Q_mm_yr=hill["Q"].sum() / years,
        export_kg=summary["export_kg"],
        yield_t_ha_yr=summary["yield_t_ha_yr"],
        storage_change_mm=sum(
            hill[k][-1] - hill[k][0] for k in ("soil", "snow", "carry")
        ),
        residual_mm=residual.sum(),
        max_abs_mm=abs(residual[j]),
        year=dates[j + 1][0],
        julian=dates[j + 1][1],
        **checks,
    )
    series = {k + "_mm": hill[k] for k in ("lateral", "Q", "deep", "ET")}
    series.update(export_kg=daily["SedLeave_kg_m"] * width, residual_mm=residual)
    return totals, series


def compare(dates, left, right):
    for key, v in left.items():
        diff = right[key] - v
        j = abs(diff).argmax()
        y, d = dates[j + len(dates) - len(v)]
        yield {
            "quantity": key,
            "year": y,
            "julian": d,
            "left": v[j],
            "right": right[key][j],
            "change": diff[j],
            "sum_change": diff.sum(),
            "sum_abs_change": abs(diff).sum(),
        }


def main(work):
    totals = []
    gaps = []
    with (HERE.parent / "20261214_daily_water_closure" / "closure.csv").open() as f:
        known = {
            (int(r["id"]), r["model"]): r["sum_mm"]
            for r in csv.DictReader(f)
            if r["method"] == "direct_with_carry"
        }
    for i, original, mode in cases():
        row = dict(original, balance=mode)
        index = list(keys(*(int(row[k]) for k in ("first_year", "years", "ofes"))))
        base = work / str(i) / mode
        width, lengths = geometry(base / "archive" / "rs")
        dates = [(y, d) for o, y, d in index if o == len(lengths)]
        series = {}
        settings = ratios(i, mode)
        for ratio in settings:
            for model in models(i, mode):
                results, series[model, ratio] = read(
                    base / ratio, row, model, index, dates, width, lengths
                )
                if (
                    model in MODELS
                    and ratio == "archive"
                    and mode == original["balance"]
                ):
                    assert format(results["residual_mm"], ".12g") == known[i, model], (
                        i,
                        model,
                    )
                totals.append(
                    dict(id=i, mode=mode, ratio=ratio, model=model, **results)
                )
        pairs = [((l, r), (m, r)) for l, m in combinations(MODELS, 2) for r in settings]
        if ("parent", "archive") in series:
            pairs += [(("parent", r), ("donor", r)) for r in settings]
        pairs += [((m, "1"), (m, r)) for m in MODELS for r in settings if r != "1"]
        for left, right in pairs:
            for delta in compare(dates, series[left], series[right]):
                gaps.append(
                    dict(
                        id=i,
                        mode=mode,
                        model_a=left[0],
                        ratio_a=left[1],
                        model_b=right[0],
                        ratio_b=right[1],
                        **delta,
                    )
                )
        print(i, mode, flush=True)
    save(work, "totals.csv", totals)
    save(work, "daily.csv", gaps)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
