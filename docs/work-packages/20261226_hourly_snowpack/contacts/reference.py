"""Closed-form flux competition and linear transport on a fixed physical grid."""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def exact(stock, recharge, v, l, hours):
    rate = v + l
    if rate == 0:
        return stock + hours * recharge, 0.0, 0.0
    change = (recharge - rate * stock) * (-math.expm1(-rate * hours)) / rate
    loss = hours * recharge - change
    return stock + change, loss * v / rate, loss * l / rate


def column(out):
    rows = []
    for name, s, r, v, l in [
        ("dry", 0.0, 0.0, 1.0, 0.5),
        ("retain", 5.0, 8.0, 0.0, 0.0),
        ("vertical", 5.0, 8.0, 1.0, 0.0),
        ("lateral", 5.0, 8.0, 0.0, 1.0),
        ("mixed", 5.0, 8.0, 1.0, 0.5),
        ("reverse", 5.0, 8.0, 0.5, 1.0),
        ("equal", 5.0, 8.0, 1.0, 1.0),
        ("recession", 5.0, 0.0, 1.0, 0.5),
    ]:
        ref = np.array(exact(s, r, v, l, 1))
        for n in (1, 2, 4, 12, 60, 120):
            for scheme in ["together", "vertical_first", "lateral_first"]:
                z = s
                down = side = 0.0
                for _ in range(n):
                    if scheme == "together":
                        z, a, b = exact(z, r, v, l, 1 / n)
                    else:
                        z += r / n
                        if scheme == "vertical_first":
                            z, a, _ = exact(z, 0, v, 0, 1 / n)
                            z, _, b = exact(z, 0, 0, l, 1 / n)
                        else:
                            z, _, b = exact(z, 0, 0, l, 1 / n)
                            z, a, _ = exact(z, 0, v, 0, 1 / n)
                    down += a
                    side += b
                balance = s + r - z - down - side
                assert abs(balance) < 1e-11
                err = max(abs(ref - np.array([z, down, side])))
                if scheme == "together":
                    assert err < 1e-11
                rows.append(
                    {
                        "case": name,
                        "s0": s,
                        "r": r,
                        "kv": v,
                        "kl": l,
                        "steps": n,
                        "scheme": scheme,
                        "close": z,
                        "down": down,
                        "side": side,
                        "max_error": err,
                        "balance": balance,
                    }
                )
    pd.DataFrame(rows).to_csv(
        out / "competition.csv", index=False, float_format="%.12g"
    )


def travel(case, n, ofes):
    """One conservative upwind step per physical clock tick. Unit width."""
    dx = 80.0 / n
    x = (np.arange(n) + 0.5) * dx
    # Synthetic kinematic reference, not a fitted field relation.
    y = 0.2
    slope = np.where(x < 40.0, 0.30, 0.10) if case == "concave" else np.full(n, 0.20)
    depth = np.where(x < 60.0, 1.6, 0.4) if case == "shallow" else np.full(n, 1.6)
    v = 0.0324 * slope / np.hypot(1, slope) / y
    flat = 0.0324 * 0.2 / math.hypot(1, 0.2) / y
    cap = depth * y
    base = flat * 1.6 * y / 8
    surge = 3 * base
    duration = 20 / flat
    ticks = math.ceil(duration * max(v) / (0.8 * dx))
    dt = duration / ticks
    reference = sum(dx / v)
    # The steady background is unlabelled. Tag the excess supply only.
    steady = base / v
    stock = steady.copy()
    tracer = np.zeros(n)
    signals = []
    spills = []
    worst = 0.0
    boundaries = np.arange(1, ofes + 1) * n // ofes - 1
    assert n % ofes == 0
    # Keep flux arrays continuous across management boundaries. Audit the
    # volume change separately in each management interval.
    for h in range(math.ceil((duration + 8 * reference) / dt)):
        pulse = surge if h < ticks else 0.0
        q = np.array([stock * v, tracer * v])
        incoming = np.roll(q, 1, axis=1)
        incoming[:, 0] = [base + pulse, pulse]
        proposed = np.array([stock, tracer]) * (1 - v * dt / dx) + incoming * (dt / dx)
        spill = np.maximum(0.0, proposed[0] - cap)
        returned = np.array([spill, spill * proposed[1] / proposed[0]])
        new = proposed - returned
        assert (new >= 0.0).all() and (new[1] <= new[0]).all()
        net = (new - np.array([stock, tracer]) + returned) * dx
        observed = net.reshape(2, ofes, -1).sum(axis=2)
        expected = (incoming[:, np.r_[0, boundaries[:-1] + 1]] - q[:, boundaries]) * dt
        worst = max(worst, abs(observed - expected).max())
        stock, tracer = new
        signals.append((q[0, -1] - base, q[1, -1]))
        spills.append(returned.sum(axis=1) * dx)
    output = np.array(signals)
    returned = np.sum(spills, axis=0)
    remain = np.array([(stock - steady).sum(), tracer.sum()]) * dx
    target = surge * duration
    exported = output.sum(axis=0) * dt
    err = target - exported - returned - remain
    assert abs(err).max() < 1e-10 and worst < 1e-11
    centroid = ((np.arange(len(output)) + 0.5) * dt) @ output / output.sum(
        axis=0
    ) - duration / 2
    return [
        {
            "case": case,
            "cells": n,
            "ofes": ofes,
            "dx": dx,
            "dt": dt,
            "signal": signal,
            "input_m3": target,
            "exit_m3": exported[i],
            "return_m3": returned[i],
            "final_m3": remain[i],
            "peak_m3_h": output[:, i].max(),
            "reference_h": reference,
            "centroid_h": centroid[i],
            "error_m3": err[i],
            "max_segment_error_m3": worst,
        }
        for i, signal in enumerate(["excess", "tag"])
    ]


def transport(out):
    rows = []
    for case in ["uniform", "concave", "shallow"]:
        for n in [20, 40, 80, 160]:
            for count in [1, 2, 4, 10]:
                rows.extend(travel(case, n, count))
    df = pd.DataFrame(rows)
    grouped = df.groupby(["case", "cells", "signal"])
    for key in ["exit_m3", "return_m3", "peak_m3_h", "final_m3", "centroid_h"]:
        assert (grouped[key].nunique() == 1).all()
    checks = df.query("case!='shallow'")
    assert (checks.centroid_h - checks.reference_h).abs().max() < 1e-7
    df.to_csv(out / "routing.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    column(folder)
    transport(folder)
