"""Verify the independent GW1 intake controls and compare spill-onset clocks."""

import ast
import csv
import math
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

root = Path(sys.argv[1])
prior = Path(__file__).resolve().parents[1] / "gw01"
old = {}
for row in csv.DictReader((prior / "dry.csv").open()):
    key = float(row["runon_m3"]), float(row["base_m3"]), row["choice"]
    old[key] = [
        float(row[k]) for k in ("loss_m3", "routed_m3", "peak_600s_m3_s", "unmet_m3")
    ]
new = {}
for line in (root / "probes.log").read_text().splitlines():
    if "gw6dry," not in line:
        continue
    q, f, mode, *rest = line.partition("gw6dry,")[2].split(",")
    key = float(q), float(f), mode
    new[key] = list(map(float, rest))
    if mode != "connected":
        assert new[key] == old[key], (key, new[key], old[key])
assert len(old) == 90 and len(new) == 120
with (root / "dry-limit.csv").open("w") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(
        [
            "runon_m3",
            "spring_m3",
            "legacy_m3",
            "forced_off_m3",
            "forced_on_m3",
            "connected_m3",
            "connected_loss_m3",
            "peak_600s_m3_s",
        ]
    )
    for (q, s, m), v in new.items():
        if m != "connected":
            continue
        out.writerow(
            [q, s, *(new[q, s, k][1] for k in ("auto", "off", "on")), v[1], v[0], v[2]]
        )
        # Runon and no runon both approach the same fixed intake limit.
        if s == 0:
            np.testing.assert_allclose(
                v[:3], new[q, 1.0e-12, m][:3], atol=1.0e-12, rtol=4 * 2**-23
            )


def trace(i):
    rows = []
    for line in (root / f"hour-{i}.log").read_text().splitlines():
        if line.startswith("gw4,"):
            _, _y, _j, idx, _a, vol, values = line.split(",", 6)
            assert idx == "0"
            row = ast.literal_eval(values)
            assert math.isclose(
                sum(row), float(vol), rel_tol=32 * sys.float_info.epsilon
            )
            rows.append(row)
    return np.asarray(rows)


def clock(hourly, steps):
    # Same real hill inputs in both shadows. Exclude J in both so a shifted
    # release cannot silently accept bed water already used by the soil run.
    stock, pending = 18.0, 0.0
    decay = -math.expm1(-1 / (10 * steps))
    result = []
    for day in hourly:
        admitted = 0.0
        for v in np.array_split(day, steps):
            withdrawal = stock * decay
            admitted += pending + 0.8 * withdrawal
            stock += sum(v) - withdrawal
            pending = max(0.0, stock - 21.6)
            stock = min(stock, 21.6)
        result.append((admitted, pending))
    return np.asarray(result)


hourly = sum(trace(i) for i in [1, 2, 3])
l = pq.read_table(root / "control/interchange/reach_groundwater.parquet")


def first(name):
    return l[name].to_numpy()[::3]


np.testing.assert_allclose(
    hourly.sum(axis=1), first("hill_recharge_m3"), rtol=64 * sys.float_info.epsilon
)
day = clock(hourly, 1)
hour = clock(hourly, 24)
with (root / "timing.csv").open("w") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(
        [
            "date",
            "hill_m3",
            "actual_bed_m3",
            "actual_admission_m3",
            "actual_pending_m3",
            "daily_admission_m3",
            "daily_pending_m3",
            "hourly_admission_m3",
            "hourly_pending_m3",
        ]
    )
    diff = day[:, 0] - hour[:, 0]
    targets = [
        np.argmax(abs(diff)),
        np.flatnonzero(day[:, 1] > 0)[0],
        np.flatnonzero(first("closing_spill_m3") > 0)[0],
    ]
    for d in sorted(
        {t + k for t in targets for k in range(-1, 3) if 0 <= t + k < len(day)}
    ):
        out.writerow(
            [
                first("date")[d],
                sum(hourly[d]),
                first("channel_recharge_m3")[d],
                first("spring_m3")[d] + first("opening_spill_m3")[d],
                first("closing_spill_m3")[d],
                *day[d],
                *hour[d],
            ]
        )
