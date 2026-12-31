"""Isolate the 95% conductivity switch in the unfrozen Cedar October replay."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from clock import batches


def solve(task):
    batch, rate, rule = task
    # Unfrozen, uniform materials only. Check the shared properties before
    # using scalar lists for the fine clock sweep.
    first = batch[0][0]
    assert first["year"] == 1994
    for hour in batch:
        for r in hour:
            assert not r["ice"].any()
            for field in ("k", "cap", "fc", "th", "hk", "full"):
                assert np.array_equal(r[field], first[field])
    n = len(batch[0])
    cap, fc, th, hk = (first[f].tolist() for f in ("cap", "fc", "th", "hk"))
    k = (first["k"] / rate).tolist()
    lateral = (first["full"] / rate).tolist()
    m = len(cap)
    s = [r["opening"].tolist() for r in batch[0]]
    start = sum(map(sum, s))
    total = seep = side = other = spill = 0.0
    rows = []
    for j, hour in enumerate(batch):
        supply = [(r["intake"] / rate).tolist() for r in hour]
        sinks = [r["sink"].tolist() for r in hour]
        for i, r in enumerate(hour):
            if j:
                for z, d in enumerate(r["opening"] - batch[j - 1][i]["close"]):
                    applied = max(float(d), -s[i][z])
                    s[i][z] += applied
                    other += applied
            total += sum(supply[i]) * rate
        changed = [0] * m
        out = [0.0] * m
        for tick in range(rate):
            link = [0.0] * m
            for i, a in enumerate(s):
                for z in range(m):
                    a[z] += supply[i][z] + link[z]
                for z in reversed(range(m)):
                    water = a[z]
                    if z == m - 1:
                        v = min(max(0.0, water - fc[z]) / (24 * rate), k[z])
                        room = 0.0
                    else:
                        rel = water / cap[z]
                        own = rel >= 0.95
                        lower = a[z + 1] >= 0.95 * cap[z + 1]
                        switched = (own and rule in ("both", "donor")) or (
                            lower and rule in ("both", "receiver")
                        )
                        scale = 1.0 if switched else max(0.002, min(rel, 1.0) ** hk[z])
                        room = max(0.0, cap[z + 1] - a[z + 1])
                        v = min(k[z] * scale, room)
                        if switched and rel < 1.0 and v > 0.0 and water > fc[z]:
                            changed[z] += 1
                    mobile = max(0.0, water - th[z])
                    lat = lateral[z] * min(1.0, mobile / (cap[z] - th[z]))
                    link[z] = lat if lat + v <= mobile else mobile * lat / (lat + v)
                    a[z] -= link[z]
                    down = min(v, max(0.0, a[z] - fc[z]))
                    a[z] -= down
                    if z == m - 1:
                        seep += down
                    else:
                        a[z + 1] += down
                for z in reversed(range(m)):
                    if tick == rate - 1:
                        debit = min(a[z], sinks[i][z])
                        a[z] -= debit
                        other -= debit
                    if z > 0:
                        a[z - 1] += max(0.0, a[z] - cap[z])
                        a[z] = min(a[z], cap[z])
                    elif a[z] - cap[z] > 1e-6:
                        spill += a[z] - cap[z]
                        a[z] = cap[z]
            for z in range(m):
                out[z] += link[z]
        side += sum(out)
        err = (
            (start + total + other - sum(map(sum, s)) - seep - side - spill) * 1000 / n
        )
        assert abs(err) < 1e-8 and min(map(min, s)) >= -1e-12
        rows.append(
            {
                "rate": rate,
                "rule": rule,
                "hour": j + 1,
                "error": err,
                "lateral": sum(out) * 1000 / n,
                **{f"out_{z}": v * 1000 / n for z, v in enumerate(out)},
                **{f"active_{z}": v / (rate * n) for z, v in enumerate(changed)},
            }
        )
    return rows


def main(work):
    batch = next(batches(work, "cedar", 40))
    rates = (1, 4, 12, 60, 90, 120, 180, 240, 480)
    with ProcessPoolExecutor(16) as pool:
        runs = list(
            pool.map(
                solve,
                [
                    (batch, rate, rule)
                    for rate in rates
                    for rule in ("both", "donor", "receiver", "power")
                ],
            )
        )
    frame = pd.DataFrame([row for run in runs for row in run])
    totals = frame.groupby(["rate", "rule"]).lateral.sum().unstack()
    print(totals, flush=True)
    check = (
        pd.read_csv(work / "clock.csv")
        .query("year==1994 and soil_m==2")
        .set_index("steps_per_hour")
    )
    np.testing.assert_allclose(
        totals.loc[check.index, "both"], check.lateral, rtol=1e-8
    )
    totals.to_csv(work / "switch.csv", float_format="%.11g")
    frame.query("rate in [60,120] and rule=='both'").to_csv(
        work / "layers.csv", index=False, float_format="%.11g"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
