"""Match the slow-flow target with downstream armoring on corrected widths."""

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from route import BINARY, HERE, name, stage

work = Path(sys.argv[1]).resolve()
out = work / "report"
d = pd.read_csv(work / "inputs.csv", index_col=0, parse_dates=["date"])
fit = d.loc["1982":"1985"]
test = d.loc["1986":"1992-09-29"]
slow = fit[(fit.event == 0) & (fit.surface_m3 == 0)]
root = work / "armor"
root.mkdir()
coef = pd.read_csv(HERE.parent / "20261214_blackwood_widths/blackwood_widths.csv")
assert coef.wepp_id.to_list() == list(range(587, 893))
area = np.log(coef.fixed_areaup_m2.to_numpy())
x = (area - area.min()) / (area.max() - area.min())
slope = (work / "corrected/runs/pw0.slp").read_text().splitlines()
np.testing.assert_array_equal([float(row.split()[1]) for row in slope[2::3]], coef.rebuilt_wepp_m)
length = np.array([float(line.split()[1]) for line in slope[3::3]])
spec = {}
# Start at the same length-weighted mean K. Refit its scale by training
# export on the same dates as the uniform calibration. Repeat with rising shear.
for pa in [10, 19, 30]:
    for reduction in [1, 10]:
        for up in [False, True]:
            if reduction == 1 and not up:
                continue
            weight = reduction ** (-x)
            tau = pa * (50 / pa) ** x if up else np.repeat(pa, len(x))
            label = f"head{pa}_end{50 if up else pa}_Kdiv{reduction}"
            spec[label] = (1e-6 * weight / np.average(weight, weights=length), tau)


def run(label):
    k, tau = spec[label]
    dest = root / label
    deck = stage(work / "corrected", dest, 1, 19)
    for file, first, step, col in [("pw0.chn", 12, 10, 1), ("pw0.sol", 3, 3, 6)]:
        path = dest / "runs" / file
        lines = path.read_bytes().splitlines(keepends=True)
        ix = [i for i in range(first, len(lines), step) if lines[i].strip()]
        for i, a, b in zip(ix, k, tau, strict=True):
            tok = list(re.finditer(rb"\S+", lines[i]))
            values = f"{a:.16g} {b:.16g}".encode()
            lines[i] = lines[i][: tok[col].start()] + values + lines[i][tok[col + 1].end() :]
        path.write_bytes(b"".join(lines))
    env = {key: v for key, v in os.environ.items() if not key.startswith("WEPP_")}
    subprocess.run(
        [BINARY, "watershed", deck, dest / "routed", "--threads", "2"], check=True, env=env
    )
    print("complete", label, flush=True)


base = work / "widths" / name(1, 19) / "routed"
ref = pd.read_csv(base / "water_events.csv", float_precision="round_trip")
ref.index = d.index
results = []
windows = pd.read_csv(HERE.parent / "20261215_interval_channel/events.csv")
for phase in ["original", "matched"]:
    labels = list(spec) if phase == "original" else [k for k in spec if k.startswith("matched")]
    with ThreadPoolExecutor(9) as pool:
        list(pool.map(run, labels))
    for label in labels:
        k, tau = spec[label]
        coef[label + "_K"] = k
        coef[label + "_Pa"] = tau
        route = root / label / "routed"
        for file in ("chan.out", "chanwb.out"):
            assert (base / file).read_bytes() == (route / file).read_bytes()
        data = pd.read_csv(route / "water_events.csv", float_precision="round_trip")
        data.index = d.index
        assert data.iloc[:, :5].equals(ref.iloc[:, :5])
        load = data.outlet_sediment_kg
        assert np.isfinite(load).all() and (load >= 0).all()
        if phase == "original":
            scale = slow.obs_kg.sum() / load.loc[slow.index].sum()
            spec["matched_" + label] = (scale * k, tau)
        diff = load - ref.outlet_sediment_kg
        day = diff.abs().idxmax()
        results.append(
            {
                "trial": label,
                "phase": phase,
                "head_K": k.max(),
                "end_K": k.min(),
                "head_Pa": tau.min(),
                "end_Pa": tau.max(),
                "mean_K": np.average(k, weights=length),
                "full_kg": load.sum(),
                "max_date": day.date(),
                "original_kg": ref.outlet_sediment_kg[day],
                "trial_kg": load[day],
            }
        )
        d[label] = load
coef.to_csv(out / "armoring_coefficients.csv", index=False, float_format="%.16g")
scores, events = [], []
for period, days in [("fit", fit), ("test", test)]:
    wet = days.event > 0
    low = (~wet) & (days.surface_m3 == 0)
    largest = days[wet].groupby("event").obs_kg.sum().nlargest(2).index
    flood = days.event.isin(largest)
    for item in results:
        label = item["trial"]
        sim = d[label].loc[days.index]
        ratios = []
        for w in windows[windows.period == period].itertuples():
            kg = sim.loc[w.start : w.end].sum()
            obs = days.obs_kg.loc[w.start : w.end].sum()
            ratios.append(kg / obs)
            events.append(
                {
                    "trial": label,
                    "period": period,
                    "start": w.start,
                    "end": w.end,
                    "event": w.event,
                    "obs_kg": obs,
                    "sim_kg": kg,
                    "ratio": kg / obs,
                    "hit": 0.5 <= kg / obs <= 1.5,
                }
            )
        med = np.median(abs(np.log(ratios)))
        a = sim[low].sum() / days.obs_kg[low].sum()
        b = sim.sum() / days.obs_kg.sum()
        scores.append(
            dict(
                **item,
                period=period,
                hits=sum(0.5 <= r <= 1.5 for r in ratios),
                median_log_error=med,
                objective=(med + abs(np.log(a)) + abs(np.log(b))) / 3,
                slow_kg=sim[low].sum(),
                top2_kg=sim[flood].sum(),
                event_kg=sim[wet].sum(),
                all_kg=sim.sum(),
                all_bias_pct=(b - 1) * 100,
            )
        )
    if period == "fit":
        best = min(scores, key=lambda s: (s["objective"], -s["hits"]))
        print("Fit pick", best["trial"], flush=True)
for key, rows in [("armoring_scores", scores), ("armoring_events", events)]:
    pd.DataFrame(rows).to_csv(out / f"{key}.csv", index=False, float_format="%.12g")
