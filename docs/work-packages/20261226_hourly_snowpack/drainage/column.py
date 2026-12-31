"""Independent reconstruction for distributed event hours. Units m and h."""

import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contacts"))
from columns import DATES, f32


def records(home, b, hill, count):
    steps = defaultdict(dict)
    with (home / f"{hill}.err").open() as stream:
        for line in stream:
            if line[:2] not in ("W,", "K,", "G,", "P,", "F,"):
                continue
            key, y, j, i, h, *x = line.split(",")
            if (int(y), int(j)) in DATES[b]:
                steps[int(i), int(y), int(j), int(h)][key] = np.array(x, float)
    assert len(steps) == 24 * count * len(DATES[b]), (home, hill, len(steps))
    for (i, y, j, h), r in sorted(steps.items()):
        raw, ice, fc, th, ul = r["W"][3:].reshape(-1, 5).T
        pre, dz, k, kh, hk, _ks = r["K"][1:].reshape(-1, 6).T
        assert r["K"][0] >= -1e-12
        received = pre - raw
        received[:2] += r["K"][0] / 2
        assert abs(received.sum() - r["W"][1]) < 1e-12
        close, draw = r["F"][2:].reshape(-1, 2).T
        p = r["P"][1:]
        g = r["G"][2:]
        slope, length = f32(r["G"][:2])
        # Depth-integrated transmissivity divided by length, projected on slope.
        full = f32(dz) * f32(kh) * 3600 * slope / math.hypot(1, slope) / length
        assert np.all(f32(fc) <= f32(th)) and np.all(f32(th) < f32(ul))
        yield {
            "basin": b,
            "hill": hill,
            "ofe": i,
            "year": y,
            "julian": j,
            "hour": h + 1,
            "area": r["W"][0],
            "opening": raw,
            "ice": ice,
            "input": received,
            "sink": p - g,
            "post": p,
            "close": close,
            "draw": draw,
            "total": r["F"][0],
            "ret": r["F"][1],
            "seep": r["P"][0],
            "full": full,
            "fc": f32(fc),
            "th": f32(th),
            "cap": f32(ul),
            "dz": f32(dz),
            "k": f32(k) * 3600,
            "hk": f32(hk),
        }


def demand(s, r, power):
    if power:
        return r["full"] * np.clip(s / r["cap"], 0.0, 1.0) ** r["hk"]
    return r["full"] * np.clip((s - r["th"]) / (r["cap"] - r["th"]), 0.0, 1.0)


def step(opening, r, arm, n=1, last=True, space=False):
    # Move the same vertical water as the bottom-up loop. A lower layer
    # has already given up its own drainage before its upper contact runs.
    if arm == "room":
        space = True
        arm = "joint"
    s = opening + r["input"] / n
    cap, fc, th = r["cap"], r["fc"], r["th"]
    ice = r.get("ice", np.zeros_like(s))
    full = cap
    if arm == "control":
        assert not ice.any()
    cap = np.maximum(0.0, cap - ice)
    liquid_fc = np.maximum(0.0, fc - ice)
    joint = arm in ("joint", "power", "curve")
    power = arm in ("power", "curve")
    reserve = fc if arm == "power" else th
    mobile = np.maximum(0.0, s - reserve)
    side = demand(s, r, power) / n
    draw = np.zeros_like(s)
    down = np.zeros_like(s)
    first = np.zeros_like(s)
    for i in reversed(range(len(s))):
        excess = max(0.0, s[i] - liquid_fc[i])
        if i == len(s) - 1:
            v = min(r["k"][i], excess / 24) / n
        else:
            rel = (s[i] + ice[i]) / full[i]
            scale = (
                1.0
                if rel >= 0.95 or s[i + 1] + ice[i + 1] >= 0.95 * full[i + 1]
                else max(0.002, max(0.0, rel) ** r["hk"][i])
            )
            v = r["k"][i] * scale / n
            if space:
                v = min(v, max(0.0, cap[i + 1] - s[i + 1]))
        if joint:
            # Integrate two constant potential rates for their common
            # mobile period. Only vertical drainage continues below reserve.
            first[i] = min(side[i], max(0.0, mobile[i] - v))
            draw[i] = (
                side[i]
                if v + side[i] <= mobile[i]
                else mobile[i] * side[i] / (v + side[i])
            )
            s[i] -= draw[i]
        down[i] = min(v, max(0.0, s[i] - liquid_fc[i]))
        s[i] -= down[i]
        if i + 1 < len(s):
            s[i + 1] += down[i]
    post = s.copy()
    sink = np.minimum(s, r["sink"]) if last else np.zeros_like(s)
    s -= sink
    up = np.zeros_like(s)
    for i in reversed(range(1, len(s))):
        up[i] = max(0.0, s[i] - cap[i])
        s[i] = min(s[i], cap[i])
        s[i - 1] += up[i]
    if not joint:
        free = np.maximum(0.0, s - th)
        if arm in ("control", "local"):
            free[:-1] *= s[1:] >= full[1:]
        potential = demand(s, r, False) / n
        if arm == "control":
            amount = potential[free > 0].sum()
            draw = np.minimum(
                free, np.maximum(0.0, amount - np.r_[0.0, free.cumsum()[:-1]])
            )
        else:
            draw = np.minimum(free, potential)
        s -= draw
    if s[0] - cap[0] > 1e-6:
        up[0] = s[0] - cap[0]
        s[0] = cap[0]
    error = (
        opening
        + r["input"] / n
        - s
        - sink
        - draw
        - down
        + np.r_[0.0, down[:-1]]
        - up
        + np.r_[up[1:], 0.0]
    )
    assert np.max(np.abs(error)) < 1e-13 and s.min() >= -1e-12
    return {
        "close": s,
        "post": post,
        "draw": draw,
        "first": first,
        "down": down,
        "up": up,
        "sink": sink,
    }


def verify(r, out):
    # Compare independently to observed storage at both phases, debits and boundary fluxes.
    return 1000 * max(
        *(abs(out[k] - r[k]).max() for k in ("close", "post", "draw")),
        abs(out["down"][-1] - r["seep"]),
        abs(out["up"][0] - r["ret"]),
        abs(out["draw"].sum() - r["total"]),
    )
