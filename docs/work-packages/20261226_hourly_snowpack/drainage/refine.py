"""Carry independent experimental columns with observed hourly boundaries."""

import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from column import records, step
from histories import ARMS, LEVEL, MAPS


def refine(args):
    batch, arm = args
    first = batch[0]
    rows = []
    for n in (1, 2, 4, 12, 60, 120):
        s = first["opening"].copy()
        side = returned = seep = sinks = received = gross = 0.0
        for i, r in enumerate(batch):
            if i:
                delta = r["opening"] - batch[i - 1]["close"]
                s += delta
                sinks -= delta.sum()
            received += r["input"].sum()
            for part in range(n):
                out = step(
                    s,
                    r,
                    "joint" if arm == "room" else arm,
                    n,
                    part == n - 1,
                    arm == "room",
                )
                gross += np.minimum(out["down"][:-1], out["up"][1:]).sum()
                side += out["draw"].sum()
                returned += out["up"][0]
                seep += out["down"][-1]
                sinks += out["sink"].sum()
                s = out["close"]
        change = (s - first["opening"]).sum()
        err = 1000 * (received - change - side - returned - seep - sinks)
        assert abs(err) < 1e-8
        rows.append(
            {
                "basin": first["basin"],
                "year": first["year"],
                "ofe": first["ofe"],
                "arm": arm,
                "steps": n,
                "input": received * 1000,
                "sink": sinks * 1000,
                "seep": seep * 1000,
                "lateral": side * 1000,
                "returned": returned * 1000,
                "stock": change * 1000,
                "counterflow": gross * 1000,
                "error": err,
            }
        )
    return rows


def main(work, out):
    groups = defaultdict(list)
    for b in LEVEL:
        count = len(MAPS[(MAPS.basin == b) & (MAPS.hill == 1)])
        for r in records(work / b / "D", b, 1, count):
            groups[b, r["year"], r["ofe"]].append(r)
    with ProcessPoolExecutor(6) as pool:
        frames = list(
            pool.map(
                refine,
                [
                    (batch, arm)
                    for batch in groups.values()
                    for arm in ["control", *ARMS]
                ],
            )
        )
    pd.DataFrame([row for frame in frames for row in frame]).to_csv(
        out / "refine.csv", index=False, float_format="%.11g"
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
