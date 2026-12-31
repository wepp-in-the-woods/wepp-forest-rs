"""Reconstruct the two contact fluxes and lateral draws from same-layer traces."""

import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

DATES = {"cedar": {(1994, 299), (1994, 300), (1999, 329)}, "blackwood": {(1997, 1)}}


def f32(x):
    return np.asarray(x, dtype=np.float32).astype(float)


def read(root, b, m):
    steps = defaultdict(dict)
    for line in (root / b / m / "err").read_text().splitlines():
        if not line.startswith(("W,", "K,", "P,", "G,", "F,")):
            continue
        kind, y, j, i, h, *values = line.split(",")
        if (int(y), int(j)) in DATES[b]:
            steps[int(i), int(y), int(j), int(h)][kind] = np.array(values, float)
    assert len(steps) == 24 * len(DATES[b]) * (2 if b == "blackwood" else 1)
    for (i, y, j, h), rec in sorted(steps.items()):
        assert set(rec) == set("WKPGF")
        raw, ice, fc, th, cap = rec["W"][3:].reshape(-1, 5).T
        assert not ice.any()
        pre, dz, k, kh, hk, ks = rec["K"][1:].reshape(-1, 6).T
        surface = rec["K"][0]
        assert surface >= 0 or (
            abs(surface) <= 4 * np.spacing(rec["W"][1]) and min(pre[:2]) > -surface
        )
        close, draw = rec["F"][2:].reshape(-1, 2).T
        added = pre - raw
        added[:2] += surface / 2
        if m == "D":
            assert abs(added.sum() - rec["W"][1]) < 1e-12
        p = rec["P"][1:]
        g = rec["G"][2:]
        yield {
            "basin": b,
            "mode": m,
            "ofe": i,
            "year": y,
            "julian": j,
            "hour": h + 1,
            "opening": raw,
            "fc": f32(fc),
            "threshold": f32(th),
            "limit": f32(cap),
            "received": added,
            "down": (
                pre + np.r_[surface / 2, surface / 2, np.zeros(len(raw) - 2)] - p
            ).cumsum(),
            "post": p,
            "surface_debit": p - g,
            "up": np.cumsum((g - close - draw)[::-1])[::-1],
            "lat": draw,
            "close": close,
            "ret": rec["F"][1],
            "seep": rec["P"][0],
            "dz": f32(dz),
            "k": f32(k) * 3600,
            "kh": f32(kh) * 3600,
            "hk": f32(hk),
            "ks": f32(ks) * 3600,
            "slope": float(f32(rec["G"][0])),
            "length": float(f32(rec["G"][1])),
        }


def step(s, r, n, order, material, evap, weight=1.0):
    """Ice-free column in m and h, with the effective basal contact kept separate."""

    count = len(s)
    cap = r["limit"]
    fc = r["fc"]
    k = r["k"].copy()
    if material == "source_top":
        # Hill 1 values before surface treatment, from materials.csv, in m/h.
        k[:2] = 0.0324 if r["basin"] == "cedar" else 0.1008
    elif material == "min_pair":
        k[:-1] = np.minimum(k[:-1], r["ks"][1:])
    downward = np.zeros(count)
    capacity = np.zeros(count)
    s = s + r["received"] * weight / n
    seq = range(count - 1, -1, -1) if order == "bottom" else range(count)
    for i in seq:
        excess = max(0.0, s[i] - fc[i])
        base = i == count - 1
        rel = (
            1.0
            if base or s[i] >= 0.95 * cap[i] or s[i + 1] >= 0.95 * cap[i + 1]
            else max(0.002, (s[i] / cap[i]) ** r["hk"][i])
        )
        capacity[i] = k[i] * rel / n
        q = min(capacity[i], excess / (24 * n) if base else excess)
        downward[i] = q
        s[i] -= q
        if not base:
            s[i + 1] += q
    p = s.copy()
    sink = np.minimum(evap, s)
    s -= sink
    up = np.zeros(count)
    for i in range(count - 1, 0, -1):
        if s[i] > cap[i]:
            up[i] = s[i] - cap[i]
            s[i] = cap[i]
            s[i - 1] += up[i]
    th = r["threshold"]
    eligible = np.r_[s[1:] >= cap[1:], True]
    free = np.maximum(0.0, s - th) * eligible
    trans = np.dot(np.minimum(1.0, free / (cap - th)), r["kh"] * r["dz"])
    demand = trans * math.sin(math.atan(r["slope"])) / r["length"] / n
    draw = np.minimum(free, np.maximum(demand - np.r_[0, free.cumsum()[:-1]], 0.0))
    perched = (s[:-1] >= cap[:-1]) & (s[1:] < cap[1:])
    s -= draw
    if s[0] - cap[0] > 1e-6:
        up[0] = s[0] - cap[0]
        s[0] = cap[0]
    return s, downward, up, draw, perched, p, capacity, sink


def details(r):
    s, d, u, l, perch, p, c, _sink = step(
        r["opening"], r, 1, "bottom", "prepared", r["surface_debit"]
    )
    err = max(
        abs(d - r["down"]).max(),
        abs(u - r["up"]).max(),
        abs(l - r["lat"]).max(),
        abs(s - r["close"]).max(),
        abs(p - r["post"]).max(),
        abs(d[-1] - r["seep"]),
        abs(u[0] - r["ret"]),
    )
    meta = {k: r[k] for k in ["basin", "mode", "ofe", "year", "julian", "hour"]}
    for j, z in enumerate(r["dz"].cumsum()):
        row = {
            **meta,
            "layer": j + 1,
            "bottom_mm": round(z * 1000),
            "perched": bool(j < len(perch) and perch[j]),
            "max_err_mm": err * 1000,
        }
        for key in [
            "opening",
            "received",
            "fc",
            "threshold",
            "limit",
            "ks",
            "k",
            "kh",
            "down",
            "post",
            "surface_debit",
            "up",
            "lat",
            "close",
        ]:
            row[key] = r[key][j] * 1000
        row["capacity"] = c[j] * 1000
        row["from_above"] = r["down"][j - 1] * 1000 if j else 0.0
        row["from_below"] = r["up"][j + 1] * 1000 if j + 1 < len(s) else 0.0
        yield row


def summarize(batch, n, order, material, reset, timing="uniform"):
    start = batch[0]
    state = start["opening"].copy()
    stats = np.zeros(8)
    error = 0.0
    duration = np.zeros(len(state) - 1)
    peak = 0.0
    full = 0.0
    for j, r in enumerate(batch):
        if reset:
            state = r["opening"].copy()
        for h in range(n):
            weight = (
                1
                if timing == "uniform"
                else n * int(h == (0 if timing == "first" else n - 1))
            )
            s, d, u, l, perch, p, _c, sink = step(
                state,
                r,
                n,
                order,
                material,
                r["surface_debit"] if h + 1 == n else 0.0,
                weight,
            )
            residual = (
                state.sum()
                + r["received"].sum() * weight / n
                - s.sum()
                - l.sum()
                - d[-1]
                - u[0]
                - sink.sum()
            )
            error = max(error, abs(residual))
            duration += perch / n
            peak = max(peak, p[2] - r["limit"][2])
            full = max(full, (s[2] + l[2]) / r["limit"][2])
            stats += [
                d[1],
                d[2],
                u[2],
                u.sum() - u[0],
                u[0],
                l.sum(),
                d[-1],
                sink.sum(),
            ]
            state = s
        if j + 1 < len(batch) and not reset:
            change = batch[j + 1]["opening"] - r["close"]
            state += change
            stats[-1] -= change.sum()
            assert state.min() >= -1e-10, (start["basin"], j, n, state)
    row = {k: start[k] for k in ["basin", "ofe", "year"]}
    row.update(
        timing=timing,
        order=order,
        material=material,
        reset=reset,
        steps_per_hour=n,
        total_input=sum(r["received"].sum() for r in batch) * 1000,
        perched200_h=duration[1],
        perched400_h=duration[2],
        peak_fraction400=full,
        max_over400_mm=peak * 1000,
        max_balance_mm=error * 1000,
    )
    row.update(
        zip(
            [
                "down200",
                "down400",
                "up200",
                "up_all",
                "returned",
                "lateral",
                "deep",
                "sinks",
            ],
            stats * 1000,
            strict=True,
        )
    )
    if not reset:
        row["stock_change"] = 1000 * (state - start["opening"]).sum()
        row["budget"] = row["stock_change"] + sum(stats[4:]) * 1000 - row["total_input"]
    return row


def main(root, out):
    hours = []
    groups = defaultdict(list)
    for b in DATES:
        for m in "DS":
            for r in read(root, b, m):
                hours += list(details(r))
                if m == "D":
                    groups[b, r["ofe"], r["year"]].append(r)
    x = pd.DataFrame(hours)
    print(x.groupby(["mode", "basin"]).max_err_mm.max(), flush=True)
    assert x.max_err_mm.max() < 0.0001
    x.to_csv(out / "contacts.csv", index=False, float_format="%.12g")
    # Shorten only the refined prefix before the critical hour. Subsequent
    # inputs and the cutoff stay identical to isolate inherited stock.
    storm = groups["cedar", 1, 1994]
    starts = []
    for j in [0, 24, 25, 26, 27, 28]:
        for n in [1, 4, 60, 120]:
            # Also restart hours 4 and 5 individually to locate recycling.
            hours = storm[j : max(27, j + 1)]
            row = summarize(hours, n, "bottom", "prepared", False)
            row.update(
                start_julian=hours[0]["julian"],
                start_hour=hours[0]["hour"],
                end_hour=hours[-1]["hour"],
            )
            starts.append(row)
    assert max(abs(row["budget"]) for row in starts) < 1e-8
    pd.DataFrame(starts).to_csv(out / "starts.csv", index=False, float_format="%.11g")
    rows = []
    for batch in groups.values():
        for reset in [True, False]:
            for n in [1, 2, 4, 12, 60, 120]:
                for order in ["bottom", "top"]:
                    for material in (
                        ["prepared", "source_top", "min_pair"]
                        if n in [1, 60]
                        else ["prepared"]
                    ):
                        rows.append(summarize(batch, n, order, material, reset))
        for timing in ["first", "last"]:
            for order in ["bottom", "top"]:
                rows.append(summarize(batch, 60, order, "prepared", False, timing))
    assert max(abs(r.get("budget", 0.0)) for r in rows) < 1e-8
    assert max(r["max_balance_mm"] for r in rows) < 1e-9
    pd.DataFrame(rows).to_csv(out / "refine.csv", index=False, float_format="%.11g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
