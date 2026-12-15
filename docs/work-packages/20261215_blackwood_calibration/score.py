"""Fit first, then score fixed parameters on the later years."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from route import HERE, grid, name

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("work", type=Path)
parser.add_argument("mode", choices=["daily", "hourly", "widths"])
parser.add_argument("--fit", action="store_true", help="Only use calibration years")
args = parser.parse_args()
work = args.work
mode = args.mode
out = work / "report"
out.mkdir(exist_ok=True)
reference = name(1, 19)
folder = work / mode
prior = HERE.parent / "20261215_interval_channel"
windows = pd.read_csv(prior / "events.csv", parse_dates=["start", "end"])
d = pd.read_csv(work / "inputs.csv", parse_dates=["date"], index_col=0)
assert d.index.equals(pd.date_range("1980-01-01", "1992-12-31"))
periods = {"fit": d.loc["1982":"1985"]}
if not args.fit:
    periods["test"] = d.loc["1986":"1992-09-29"]
assert len(periods["fit"]) == 1461
baseline = folder / reference / "routed"
fields = ["year", "day", "element", "volume_m3", "peak_m3_s"]
base = pd.read_csv(baseline / "water_events.csv", float_precision="round_trip")
assert base.element.eq(892).all() and len(base) == len(d)
np.testing.assert_array_equal(base.year, d.index.year)
np.testing.assert_array_equal(base.day, d.index.dayofyear)
base.index = d.index
ref_flow = [baseline / f for f in ["chanwb.out", "chan.out"]]
events, results, histories = [], [], []
loads = {}
if mode == "daily":
    pairs = list(grid()) + [
        tuple(map(float, row.split(","))) for row in (work / "refine.txt").read_text().splitlines()
    ]
else:
    pairs = [(1, 19)] + [
        tuple(map(float, row.split(","))) for row in (work / f"{mode}.txt").read_text().splitlines()
    ]


def log_abs(ratio):
    return abs(np.log(ratio)) if ratio > 0 else np.inf


def save(rows, kind):
    pd.DataFrame(rows).to_csv(out / f"{mode}_{kind}.csv", index=False, float_format="%.12g")


for k, pa in pairs:
    trial = name(k, pa)
    dest = folder / trial
    route = dest / "routed"
    for filename, first, step, col in [("pw0.chn", 12, 10, 1), ("pw0.sol", 3, 3, 6)]:
        vals = [
            (float(r.split()[col]), float(r.split()[col + 1]))
            for r in (dest / "runs" / filename).read_text().splitlines()[first::step]
            if r.strip()
        ]
        assert vals == [(float(f"{k:g}e-6"), pa)] * 306
    data = pd.read_csv(route / "water_events.csv", float_precision="round_trip")
    data.index = d.index
    assert data[fields].equals(base[fields])
    assert all((route / f.name).read_bytes() == f.read_bytes() for f in ref_flow)
    assert np.isfinite(data.values).all() and (data.values >= 0).all()
    load = data.outlet_sediment_kg
    loads[trial] = load
    item = {"trial": trial, "K": float(f"{k:g}e-6"), "shear_Pa": pa}
    if not args.fit:
        delta = load - base.outlet_sediment_kg
        day = delta.abs().idxmax()
        row = dict(
            **item,
            water_m3=data.volume_m3.sum(),
            hills_kg=d.hills_kg.sum(),
            export_kg=load.sum(),
            net_channel_kg=load.sum() - d.hills_kg.sum(),
            max_date=day.date() if trial != reference else "",
            original_kg=base.outlet_sediment_kg[day] if trial != reference else None,
            trial_kg=load[day] if trial != reference else None,
            delta_kg=delta[day],
            may_1_1987_kg=load["1987-05-01"],
        )
        if mode == "hourly":
            b = pd.read_csv(route / "sediment_budget.csv", float_precision="round_trip")
            np.testing.assert_array_equal(b.outlet_kg, load)
            np.testing.assert_allclose(b.hills_kg, d.hills_kg, rtol=1e-8, atol=1e-7)
            np.testing.assert_allclose(
                b.hills_kg + b.detached_kg,
                b.deposited_kg + b.outlet_kg,
                rtol=306 * 144 * np.finfo(float).eps,
                atol=0.0,
            )
            assert (b[["detached_kg", "deposited_kg", "dry_deposit_kg"]] >= 0).all().all()
            row.update(
                detached_kg=b.detached_kg.sum(),
                deposited_kg=b.deposited_kg.sum(),
                max_budget_error_kg=b.residual_kg.abs().max(),
                max_class_error_kg=b.max_class_error_kg.max(),
            )
            steps = pd.read_csv(route / "sediment_steps.csv", float_precision="round_trip")
            assert np.isfinite(steps.values).all() and (steps.values >= 0).all()
            np.testing.assert_array_equal(steps.year, data.year.repeat(144))
            np.testing.assert_array_equal(steps.day, data.day.repeat(144))
            np.testing.assert_array_equal(steps.end_s, np.tile(600 * np.arange(1, 145), len(d)))
            if trial == reference:
                water = steps.mean_m3_s
            np.testing.assert_array_equal(steps.mean_m3_s, water)
            mass = steps.filter(regex="^class").values.reshape(-1, 144, 5)
            np.testing.assert_allclose(mass.sum(axis=(1, 2)), load, rtol=144 * np.finfo(float).eps)
        histories.append(row)

    for period, days in periods.items():
        sim = load.loc[days.index]
        obs = days.obs_kg
        wet = days.event > 0
        slow = ~wet & (days.surface_m3 == 0)
        high = obs[wet].groupby(days.event).sum().nlargest(2).index
        flood = days.event.isin(high)
        ratios = []
        for w in windows[windows.period == period].itertuples():
            kg = sim.loc[w.start : w.end].sum()
            measured = obs.loc[w.start : w.end].sum()
            if trial == reference and mode != "widths":
                np.testing.assert_allclose(kg, getattr(w, mode + "_kg"), rtol=1e-11)
            ratio = kg / measured
            ratios.append(ratio)
            if not args.fit:
                events.append(
                    dict(
                        **item,
                        period=period,
                        event=w.event,
                        start=w.start.date(),
                        end=w.end.date(),
                        obs_kg=measured,
                        sim_kg=kg,
                        hills_kg=w.hills_kg,
                        ratio=ratio,
                        hit=0.5 <= ratio <= 1.5,
                    )
                )
        assert len(ratios) == (19 if period == "fit" else 17)
        med = np.median([log_abs(r) for r in ratios])
        slow_error = log_abs(sim[slow].sum() / obs[slow].sum())
        total_error = log_abs(sim.sum() / obs.sum())
        low = sum(r < 0.5 for r in ratios)
        over = sum(r > 1.5 for r in ratios)
        result = dict(
            **item,
            period=period,
            objective=(med + slow_error + total_error) / 3,
            hits=len(ratios) - low - over,
            low=low,
            high=over,
            median_log_error=med,
            event_bias_pct=100 * (sim[wet].sum() / obs[wet].sum() - 1),
            all_bias_pct=100 * (sim.sum() / obs.sum() - 1),
            slow_days=slow.sum(),
        )
        for key, mask in [
            ("all", obs.notna()),
            ("event", wet),
            ("top2", flood),
            ("other", wet & ~flood),
            ("outside", ~wet),
            ("slow", slow),
            ("outside_input", ~wet & (days.hills_kg > 0)),
        ]:
            result[key + "_obs_kg"] = obs[mask].sum()
            result[key + "_kg"] = sim[mask].sum()
        results.append(result)

scores = pd.DataFrame(results)
fit = scores.query("period=='fit'").copy()
fit["distance"] = [log_abs(k / 1e-6) + log_abs(pa / 19) for k, pa in zip(fit.K, fit.shear_Pa)]
ranks = fit.sort_values(["objective", "hits", "distance"], ascending=[True, False, True])
event_only = fit.sort_values(
    ["hits", "median_log_error", "distance"], ascending=[False, True, True]
)
picks = [ranks.trial.iloc[0], event_only.trial.iloc[0]]
print(mode, "balanced and event-only", picks)
frozen = work / f"{mode}_selection.txt"
if args.fit:
    frozen.write_text("\n".join(picks) + "\n")
else:
    assert picks == frozen.read_text().splitlines()
    save(results, "scores")
    save(histories, "histories")
    save(events, "events")
    pd.DataFrame(loads).to_csv(work / f"{mode}_daily.csv", float_format="%.15g")
for period in periods:
    print(
        scores[(scores.period == period) & scores.trial.isin([reference, *picks])][
            [
                "period",
                "trial",
                "objective",
                "hits",
                "low",
                "high",
                "median_log_error",
                "event_bias_pct",
                "all_bias_pct",
                "slow_kg",
                "top2_kg",
                "other_kg",
            ]
        ].to_string(index=False)
    )
