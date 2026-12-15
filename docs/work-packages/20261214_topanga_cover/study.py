"""Join the two hourly probes to each originally eligible pair and test the mechanism."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from probe import CASES, DATES, FIELDS, read

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "20261214_topanga_mutations")
)
from analyze import METRICS, MODELS, save, select
from extract import event_dates
from extract import key as event_key
from incongruence import classify

CODES = pd.DatetimeIndex(DATES)
DAY = pd.Index(CODES.year * 1000 + CODES.dayofyear)
EXAMPLES = {
    ("undisturbed", 106): [1980006, 1980009, 1986046],
    ("burned", 78): [2006094],
    ("undisturbed", 114): [1995003],
    ("burned", 76): [2005003],
}


def daily(path, case, meta):
    data = pd.DataFrame(read(path / (case + ".bin")), columns=FIELDS, index=DAY)
    events = np.loadtxt(path / (case + ".csv"), delimiter=",")
    assert (events[:, 2] == 1).all()
    codes = (events[:, 0] * 1000 + events[:, 1]).astype(int)
    assert (np.diff(codes) > 0).all() and pd.Index(codes).isin(DAY).all()
    data["peak"] = np.nan
    data["raw"] = 0.0
    data.loc[codes[events[:, 3] == 1], "peak"] = events[events[:, 3] == 1, 5]
    data.loc[codes[events[:, 7] == 1], "raw"] = events[events[:, 7] == 1, 8]
    data["sed"] = np.nan
    data.loc[codes[events[:, 7] == 1], "sed"] = [
        float(f"{v:.1f}") for v in events[events[:, 7] == 1, 8]
    ]
    residual = (
        data.start
        + data.rain
        - data.end
        - data.q
        - data.deep
        - data.lateral
        - data.es
        - data.ep
    ) * 1000
    record = dict(
        meta,
        case=case,
        rain_mm=data.rain.sum() * 1000,
        runoff_mm=data.q.sum() * 1000,
        return_mm=data.ret.sum() * 1000,
        storm_mm=data.storm.sum() * 1000,
        sediment_kg_m=data.raw.sum(),
        peak_mm_h=data.peak.max() * 3.6e6,
        residual_mm=residual.sum(),
        max_abs_residual_mm=residual.abs().max(),
        on_date=residual.abs().idxmax(),
    )
    dest = work / "forest" / path.parent.name / path.name / case
    if case.startswith("fixed-"):
        obs = np.loadtxt(dest / "census.csv", delimiter=",")
        delivery = np.loadtxt(dest / "delivery.dat", skiprows=3, usecols=[0, 1, 2, 12])
        data["f_q"] = np.nan
        data["f_peak"] = np.nan
        data["f_sed"] = np.nan
        data.loc[event_key(obs), ["f_q", "f_peak"]] = obs[:, 3:5]
        data.loc[event_dates(delivery), "f_sed"] = delivery[:, 3]
    else:
        src = dest / "hour.bin"
        n = np.fromfile(src, "<f4").reshape(len(DAY), 36).astype(float)
        assert np.array_equal(n[:, :2], data[["year", "day"]]) and (n[:, 2] == 1).all()
        assert np.isfinite(n).all() and (n[:, 12:] >= 0).all()
        # At hour 24 WATBAL_HOURLY exports top-layer excess over its ice-adjusted limit.
        gap = n[:, 8] - n[:, 9]
        assert np.array_equal(
            np.where(gap.astype("f4") > np.float32(1e-6), gap.astype("f4"), 0.0),
            n[:, -1],
        )
        for i, key in enumerate(
            [
                "fin",
                "residue",
                "es",
                "before",
                "after",
                "top",
                "limit",
                "deep",
                "storm",
            ],
            3,
        ):
            data["f_" + key] = n[:, i]
        data["f_early"] = n[:, 12:-1].max(axis=1)
        data["f_last"] = n[:, -1]
        data["f_ret"] = np.cumsum(n[:, 12:], axis=1, dtype="f4")[:, -1].astype(float)
        record["forest_storm_mm"] = data.f_storm.sum() * 1000
        record["forest_return_mm"] = data.f_ret.sum() * 1000
        for prefix in ["", "f_"]:
            change = data[prefix + "after"] - data[prefix + "before"]
            surplus = data[prefix + "residue"] - data[prefix + "es"]
            # EVAPPM puts the unspent residue water back in the top layer.
            mask = surplus > 0
            record[prefix + "max_release_error_mm"] = (change - surplus)[
                mask
            ].abs().max() * 1000
        for key in ["last", "early", "ret", "residue"]:
            diff = (data[key] - data["f_" + key]).abs() * 1000
            record[key + "_max_gap_mm"] = diff.max()
            record[key + "_date"] = diff.idxmax()
            record[key + "_rust_mm"] = data.loc[diff.idxmax(), key] * 1000
            record[key + "_forest_mm"] = data.loc[diff.idxmax(), "f_" + key] * 1000
    return data, record


def collect():
    ledger = pd.read_parquet(census / "pairs.parquet").query('family == "cover"').copy()
    assert ledger.ofe.eq(1).all() and ledger.trial.nunique() == 528
    full, examples, parts = [], [], []
    for (scenario, hill), rows in ledger.groupby(["scenario", "hill"]):
        path = work / "runs" / scenario / f"h{hill}"
        meta = {"scenario": scenario, "hill": hill, "ofe": 1}
        series = {}
        for case in CASES + ["fixed-cover-minus", "fixed-cover-plus"]:
            data, record = daily(path, case, meta)
            if not case.startswith("fixed-"):
                original = census / "cases" / scenario / path.name / case
                before = np.loadtxt(original / "rust.csv", delimiter=",")
                current = np.loadtxt(path / (case + ".csv"), delimiter=",")
                assert np.array_equal(before[:, [0, 1, 2, 3]], current[:, [0, 1, 2, 3]])
                for vals in (before, current):
                    valid = vals[:, 3] == 1
                    active = (valid & ((vals[:, 4] > 0) | (vals[:, 5] > 0))) | (
                        vals[:, 7] == 1
                    )
                    assert (
                        pd.Index(event_key(vals[active]))
                        .isin(rows.year * 1000 + rows.day)
                        .all()
                    )
                native = np.loadtxt(original / "runs/census.csv", delimiter=",")
                assert np.array_equal(
                    event_key(native), event_key(current[current[:, 3] == 1])
                )
                fine = np.loadtxt(
                    original / f"output/H{hill}.element.dat",
                    skiprows=2,
                    usecols=[1, 2, 3, 23],
                )
                printed = pd.Series(fine[:, 3], index=event_dates(fine))
                delivery = data.raw.loc[printed.index]
                error = (delivery - printed).abs()
                record["forest_runoff_mm"] = native[:, 3].sum() * 1000
                record["forest_peak_mm_h"] = native[:, 4].max() * 3.6e6
                record["forest_element_kg_m"] = printed.sum()
                record["delivery_max_gap"] = error.max()
                record["delivery_max_gap_date"] = error.idxmax()
                record["delivery_at_gap"] = delivery.loc[error.idxmax()]
                record["delivery_native_at_gap"] = printed.loc[error.idxmax()]
                for label, col, scale in [
                    ("runoff", 4, 1000),
                    ("peak", 5, 3.6e6),
                    ("delivery", 8, 1),
                ]:
                    i = np.argmax(abs(current[:, col] - before[:, col]))
                    record[label + "_change_date"] = event_key(current)[i]
                    record[label + "_before"] = before[i, col] * scale
                    record[label + "_after"] = current[i, col] * scale
                    record[label + "_max_change"] = (
                        abs(current[i, col] - before[i, col]) * scale
                    )
                    record[label + "_parent_total_or_max"] = (
                        before[:, col].max() if col == 5 else before[:, col].sum()
                    ) * scale
                    if col != 8:
                        diff = abs(
                            current[current[:, 3] == 1, col] - native[:, col - 1]
                        )
                        record[label + "_max_gap"] = diff.max() * scale
                        record[label + "_max_gap_date"] = event_key(native)[
                            diff.argmax()
                        ]
                        record[label + "_at_gap"] = (
                            current[current[:, 3] == 1, col][diff.argmax()] * scale
                        )
                        record[label + "_native_at_gap"] = (
                            native[diff.argmax(), col - 1] * scale
                        )
            full.append(record)
            series[case] = data
            for code in EXAMPLES.get((scenario, hill), []):
                r = data.loc[code]
                item = dict(
                    meta,
                    case=case,
                    year=code // 1000,
                    day=code % 1000,
                    peak_mm_h=r.peak * 3.6e6,
                    sediment_kg_m=r.raw,
                )
                for col in [
                    "rain",
                    "start",
                    "end",
                    "q",
                    "storm",
                    "ret",
                    "lateral",
                    "ep",
                    "plant",
                    "residue",
                    "es",
                    "fin",
                    "deep",
                    "before",
                    "after",
                    "early",
                    "last",
                ]:
                    item[col + "_mm"] = r[col] * 1000
                for col in data.columns:
                    if col.startswith("f_") and not case.startswith("fixed-"):
                        item[col + "_mm"] = r[col] * 1000
                native_events = np.loadtxt(
                    work / "forest" / scenario / path.name / case / "census.csv",
                    delimiter=",",
                )
                match = native_events[event_key(native_events) == code]
                if len(match):
                    item["forest_q_mm"] = match[0, 3] * 1000
                    item["forest_peak_mm_h"] = match[0, 4] * 3.6e6
                examples.append(item)
        for case, group in rows.groupby("case"):
            codes = group.year * 1000 + group.day
            assert codes.is_unique
            group = group.copy()
            for side, name in [
                ("base", "baseline"),
                ("mut", case),
                ("fixed", "fixed-" + case),
            ]:
                sample = series[name].loc[codes].set_axis(group.index)
                if side == "fixed":
                    group["rust_fixed_q"] = sample.q.where(sample.peak.notna())
                    group["rust_fixed_peak"] = sample.peak
                    group["rust_fixed_sed"] = sample.raw.map(
                        lambda x: float(f"{x:.1f}")
                    )
                    for key in METRICS:
                        group["forest_fixed_" + key] = sample["f_" + key]
                    continue
                for col in [
                    "storm",
                    "f_storm",
                    "early",
                    "last",
                    "residue",
                    "es",
                    "f_early",
                    "f_last",
                    "f_residue",
                    "f_es",
                ]:
                    group[col + "_" + side] = sample[col]
                observed = group["forest_ret_" + side].dropna()
                assert observed.eq(sample.loc[observed.index, "f_ret"]).all()
                active = sample.peak.notna() & ((sample.q > 0) | (sample.peak > 0))
                for key in ["q", "peak", "ret"]:
                    group["rust_" + key + "_" + side] = sample[key].where(active)
                group["rust_sed_" + side] = sample.sed
                group["rust_raw_" + side] = sample.raw.where(sample.sed.notna())
            parts.append(group)
    save(work, "histories", full)
    save(work, "events", examples)
    pd.concat(parts).sort_index().to_parquet(work / "joined.parquet")


def summarize():
    b = pd.read_parquet(work / "joined.parquet")
    counts, tests, extremes, parity = [], [], [], []
    parent = pd.read_parquet(census / "pairs.parquet").loc[b.index]
    for key, (metric, scale, _) in METRICS.items():
        native = select(b, "forest", key)
        for name, source in [("parent", parent), ("corrected", b)]:
            trial = select(source, "rust", key)
            assert native.index.equals(trial.index)
            err = pd.concat(
                [(trial.x - native.x).abs(), (trial.y - native.y).abs()], axis=1
            ).max(axis=1)
            change = ((trial.y - trial.x) - (native.y - native.x)).abs()
            worst = change.idxmax()
            labels = classify(native).ge(0) != classify(trial).ge(0)
            parity.append(
                dict(
                    revision=name,
                    metric=metric,
                    eligible=len(trial),
                    labels_different=labels.sum(),
                    max_direct_gap=err.max(),
                    max_response_gap=change.max(),
                    **b.loc[
                        worst, ["scenario", "hill", "ofe", "year", "day", "case"]
                    ].to_dict(),
                    rust_base=trial.x[worst],
                    rust_mut=trial.y[worst],
                    forest_base=native.x[worst],
                    forest_mut=native.y[worst],
                )
            )
        for model in MODELS:
            f = select(b, model, key)
            p = "" if model == "rust" else "f_"
            a = b.loc[f.index]
            f["label"] = classify(f)
            last = lambda side, a=a, p=p: (
                (a[p + "last_" + side] > a[p + "early_" + side])
                & (a[p + "residue_" + side] > a[p + "es_" + side])
            )
            final = last("base") & last("mut")
            pure = (
                a[p + "storm_base"].eq(0)
                & a[p + "storm_mut"].eq(0)
                & a[p + "last_base"].add(a[p + "early_base"]).gt(0)
                & a[p + "last_mut"].add(a[p + "early_mut"]).gt(0)
            )
            f["source"] = np.select(
                [~f.has_return, pure],
                ["storm", "return_only"],
                default="mixed_or_switch",
            )
            f["late"] = final
            f["twofold"] = ~f.ratio.between(0.5, 2.0)
            if key == "peak" and model == "rust":
                detail = a.loc[
                    f.twofold, ["scenario", "hill", "ofe", "year", "day", "case"]
                ].copy()
                detail["source"] = f.source
                detail["late"] = final
                detail["incongruent"] = f.label.ge(0)
                detail["control_mm_h"] = f.x
                detail["mutant_mm_h"] = f.y
                detail["fixed_mm_h"] = a.rust_fixed_peak * scale
                detail["forest_fixed_mm_h"] = a.forest_fixed_peak * scale
                extremes.append(detail)
            for scenario, sub in f.groupby("scenario"):
                for (source, late), g in sub.groupby(["source", "late"]):
                    inc = g.label.ge(0)
                    counts.append(
                        {
                            "model": model,
                            "metric": metric,
                            "scenario": scenario,
                            "source": source,
                            "late": late,
                            "eligible": len(g),
                            "same": g.label.gt(0).sum(),
                            "ties": g.label.eq(0).sum(),
                            "inverse": g.label.lt(0).sum(),
                            "incongruent": inc.sum(),
                            "beyond_2x": g.twofold.sum(),
                            "incongruent_2x": (inc & g.twofold).sum(),
                        }
                    )
                for part, g in [
                    ("all", sub),
                    ("incongruent", sub[sub.label >= 0]),
                    ("strict", sub[sub.label > 0]),
                    ("late_strict", sub[sub.late & (sub.label > 0)]),
                    ("no_return_strict", sub[~sub.has_return & (sub.label > 0)]),
                ]:
                    h = a.loc[g.index]
                    fixed = h[model + "_fixed_" + key] * scale
                    common = fixed.gt(0)
                    orig = (g.y - g.x)[common]
                    change = (fixed - g.x)[common]
                    sign = np.sign(change) * np.where(
                        g.direction[common] == "plus", 1, -1
                    )
                    tests.append(
                        {
                            "model": model,
                            "metric": metric,
                            "scenario": scenario,
                            "subset": part,
                            "n": len(g),
                            "absent": (~common).sum(),
                            "same": sign.gt(0).sum(),
                            "ties": sign.eq(0).sum(),
                            "inverse": sign.lt(0).sum(),
                            "sum_abs": orig.abs().sum(),
                            "fixed_sum_abs": change.abs().sum(),
                            "median_abs": orig.abs().median(),
                            "fixed_median_abs": change.abs().median(),
                            "smaller": (change.abs() < orig.abs()).sum(),
                            "larger": (change.abs() > orig.abs()).sum(),
                        }
                    )
    save(work, "parity", parity)
    save(work, "directions", counts)
    save(work, "intervention", tests)
    save(work, "tails", pd.concat(extremes))


if __name__ == "__main__":
    work, census = map(Path, sys.argv[1:3])
    collect()
    summarize()
