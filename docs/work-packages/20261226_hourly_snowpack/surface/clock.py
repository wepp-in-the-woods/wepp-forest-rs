"""Refine serial Room transfers with actual cell-specific opening stocks and intake."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "drainage"))
from column import records, step, verify


def batches(root, b, n):
    by_year = {}
    for row in records(root / b / f"D-room-{n}", b, 1, n):
        key = (row["julian"], row["hour"])
        by_year.setdefault(row["year"], {}).setdefault(key, []).append(row)
    for data in by_year.values():
        batch = [data[key] for key in sorted(data)]
        for hour in batch:
            assert [r["ofe"] for r in hour] == list(range(1, n + 1))
            up = np.zeros_like(hour[0]["opening"])
            for r in hour:
                assert r["area"] == 12800 / n
                local = r["input"] - up
                assert abs(local[0] - local[1]) < 1e-12 and abs(local[2:]).max() < 1e-12
                r["intake"] = local
                up = r["draw"]
        yield batch


def run(job):
    batch, rate = job
    first = batch[0][0]
    n = len(batch[0])
    s = np.array([r["opening"] for r in batch[0]])
    initial = s.sum()
    supply = lost = unmet = leak = side = ret = gap = worst = 0.0
    for j, hour in enumerate(batch):
        for i, r in enumerate(hour):
            if j:
                offset = r["opening"] - batch[j - 1][i]["close"]
                # Day-close uptake and other inter-hour changes are prescribed
                # by the original run. A refined cell can have less to give.
                debit = np.maximum(-s[i] - offset, 0.0)
                unmet += debit.sum()
                offset = np.maximum(offset, -s[i])
                s[i] += offset
                lost -= offset.sum()
            supply += r["intake"].sum()
        for tick in range(rate):
            link = np.zeros_like(s[0])
            for i, r in enumerate(hour):
                # step divides its entire input by rate. Only the local intake
                # needs to be divided. The upstream flux already spans one tick.
                current = dict(r, input=r["intake"] + rate * link)
                out = step(s[i], current, "room", rate, tick == rate - 1)
                s[i] = out["close"]
                link = out["draw"]
                leak += out["down"][-1]
                if tick == rate - 1:
                    unmet += (r["sink"] - out["sink"]).sum()
                lost += out["sink"].sum()
                ret += out["up"][0]
                if rate == 1:
                    worst = max(worst, verify(r, out))
            side += link.sum()
        gap = max(
            gap, abs(initial + supply - s.sum() - side - leak - lost - ret) * 1000 / n
        )
    assert gap < 1e-8
    scale = 1000 / n
    return {
        "basin": first["basin"],
        "year": first["year"],
        "soil_m": 80 / n,
        "steps_per_hour": rate,
        "opening": initial * scale,
        "intake": supply * scale,
        "net_other_loss": lost * scale,
        "unavailable": unmet * scale,
        "seepage": leak * scale,
        "lateral": side * scale,
        "returned": ret * scale,
        "storage_change": (s.sum() - initial) * scale,
        "max_error_mm": gap,
        "replay_gap_mm": worst if rate == 1 else None,
    }


def main(work, fine):
    jobs = [
        (batch, rate)
        for b in ("cedar", "blackwood")
        for n in (40, 80)
        for batch in batches(work if n == 40 else fine, b, n)
        for rate in (1, 4, 12, 60, 120)
    ]
    with ProcessPoolExecutor(12) as pool:
        table = pd.DataFrame(pool.map(run, jobs))
    table.to_csv(work / "clock.csv", index=False, float_format="%.11g")
    print(table.query("steps_per_hour==1").to_string(index=False))


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
