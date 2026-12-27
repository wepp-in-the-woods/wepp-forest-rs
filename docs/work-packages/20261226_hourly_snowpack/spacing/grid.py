"""Fixed physical cells with conservative transfers across logical OFE groups."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from planes import BASINS, COUNTS, HERE

sys.path.insert(0, str(HERE.parent / "drainage"))
from column import records, step, verify


def project(s, cap):
    for j in reversed(range(1, len(cap))):
        overflow = np.maximum(0.0, s[:, j] - cap[j])
        s[:, j] -= overflow
        s[:, j - 1] += overflow


def solve(task):
    batch, n, groups, rate, arm = task
    first = batch[0]
    cap, fc, th = first["cap"], first["fc"], first["th"]
    s = np.tile(first["opening"], (n, 1))
    assert n % groups == 0
    width = n // groups
    peak = seep = returned = side = boundary = 0.0
    max_error = 0.0
    checks = []
    for h, r in enumerate(batch):
        assert not r["ice"].any()
        for k in ["fc", "cap", "th"]:
            assert np.array_equal(first[k], r[k])
        offset = r["opening"] - batch[h - 1]["close"] if h else np.zeros_like(cap)
        for tick in range(rate):
            initial = s.sum(axis=1)
            incoming = r["input"] / rate + (offset if tick == 0 else 0.0)
            s += incoming
            assert s.min() > -1e-12
            demand = r["full"] * n / rate
            wet = np.clip((s - th) / (cap - th), 0.0, 1.0)
            draw = np.zeros_like(s)
            for j in reversed(range(len(cap))):
                excess = np.maximum(0.0, s[:, j] - fc[j])
                if j == len(cap) - 1:
                    potential = np.minimum(excess / 24, r["k"][j]) / rate
                else:
                    sat = s[:, j] / cap[j]
                    scale = np.where(
                        (sat >= 0.95) | (s[:, j + 1] >= 0.95 * cap[j + 1]),
                        1.0,
                        np.maximum(0.002, sat ** r["hk"][j]),
                    )
                    potential = scale * r["k"][j] / rate
                    if arm == "room":
                        potential = np.minimum(
                            potential, np.maximum(0.0, cap[j + 1] - s[:, j + 1])
                        )
                if arm == "room":
                    lat = wet[:, j] * demand[j]
                    draw[:, j] = lat * np.minimum(
                        1.0,
                        np.maximum(0.0, s[:, j] - th[j])
                        / np.where(lat + potential > 0.0, lat + potential, 1.0),
                    )
                    s[:, j] -= draw[:, j]
                down = np.minimum(potential, np.maximum(0.0, s[:, j] - fc[j]))
                s[:, j] -= down
                if j == len(cap) - 1:
                    leak = down
                else:
                    s[:, j + 1] += down
            sink = np.minimum(s, r["sink"]) if tick == rate - 1 else np.zeros_like(s)
            s -= sink
            project(s, cap)
            if arm == "open":
                draw = np.minimum(
                    np.maximum(0.0, s - th),
                    demand * np.clip((s - th) / (cap - th), 0.0, 1.0),
                )
                s -= draw
            # A cell cannot spend its neighbor's export until the next tick.
            # Post internal transfers and explicit group-boundary messages separately.
            cells = s.reshape(groups, width, -1)
            flux = draw.reshape(groups, width, -1)
            cells[:, 1:] += flux[:, :-1]
            cells[1:, 0] += flux[:-1, -1]
            project(s, cap)
            spill = np.where(s[:, 0] - cap[0] > 1e-6, s[:, 0] - cap[0], 0.0)
            s[:, 0] -= spill
            assert s.min() >= -1e-12
            delta = (
                s.sum(axis=1)
                - initial
                - incoming.sum()
                + leak
                + sink.sum(axis=1)
                + spill
            )
            face = flux[:, -1].sum(axis=1)
            gap = (
                delta.reshape(groups, width).sum(axis=1) + face - np.r_[0.0, face[:-1]]
            )
            max_error = max(max_error, abs(gap).max() * 1000 / width)
            q = face[-1] / n
            side += q
            returned += spill.mean()
            seep += leak.mean()
            boundary += incoming.sum() - sink.sum() / n
            peak = max(peak, q * rate)
            checks.append([q, spill.mean(), leak.mean(), *s.ravel()])
    change = s.sum() / n - first["opening"].sum()
    closure = (boundary - side - returned - seep - change) * 1000
    assert abs(closure) < 1e-8 and max_error < 1e-8
    # With the linear law, the local speed of lateral perturbations is
    # d(Kh dz sin(theta) wet)/dS in m/h. Exclude vertical feedback here.
    vmax = max((r["full"] * 80 / (cap - th)).max() for r in batch)
    row = {
        "basin": first["basin"],
        "year": first["year"],
        "arm": arm,
        "cells": n,
        "groups": groups,
        "metres": 80 / n,
        "steps": rate,
        "vmax": vmax,
        "courant": vmax * n / (80 * rate),
        "forcing": boundary * 1000,
        "storage": change * 1000,
        "lateral": side * 1000,
        "returned": returned * 1000,
        "seepage": seep * 1000,
        "peak_mm_h": peak * 1000,
        "max_group_gap": max_error,
        "closure": closure,
    }
    # Include every position and tick in the grouping comparison.
    if n == 40 and rate == 4:
        import hashlib

        row["trace_sha256"] = hashlib.sha256(
            np.asarray(checks, dtype="<f8").tobytes()
        ).hexdigest()
    return row


def main(work, out):
    jobs = []
    for b in BASINS:
        groups = {}
        for r in records(work / b / "D-open-1", b, 1, 1):
            assert verify(r, step(r["opening"], r, "open")) < 1e-5
            groups.setdefault(r["year"], []).append(r)
        for batch in groups.values():
            for arm in ["open", "room"]:
                for n in [*COUNTS, 80, 160]:
                    for rate in [1, 4, 12, 24, 48, 96] if n >= 40 else [1, 4, 12, 24]:
                        for g in COUNTS if n == 40 and rate == 4 else [1]:
                            jobs.append((batch, n, g, rate, arm))
    with ProcessPoolExecutor(10) as pool:
        result = pd.DataFrame(pool.map(solve, jobs))
    same = result.dropna(subset=["trace_sha256"]).groupby(["basin", "year", "arm"])
    assert (
        len(same) == 6
        and (same.size() == 6).all()
        and (same.trace_sha256.nunique() == 1).all()
    )
    result.to_csv(out / "grid.csv", index=False, float_format="%.11g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
