"""Switch the storm rule only, starting with each run's own antecedent history."""

import math
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from contacts import RULES
from replay import selected, source

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "20261226_hourly_snowpack/contacts")
)
from columns import DATES, f32


def storm(batch, rule):
    # K is local intake before percolation. Re-route the previous cell's
    # actual debit rather than imposing the original gross receipt.
    stock = {}
    previous = {}
    link = np.empty(0)
    start = added = debit = unmet = bottom = lateral = returned = 0.0
    gap = 0.0
    for key in sorted(batch):
        j, t, i = key
        values = batch[key]
        w, k, p, g, f = (values[z] for z in (b"W", b"K", b"P", b"G", b"F"))
        area = w[0]
        raw, ice, fc, th, cap = w[3:].reshape(-1, 5).T
        _pre, dz, kv, kh, hk, _ks = k[1:].reshape(-1, 6).T
        fc, th, cap, dz, kv, kh, hk = map(f32, (fc, th, cap, dz, kv, kh, hk))
        slope, length = f32(g[:2])
        geom = 3600 * float(f32(math.sin(float(f32(math.atan(slope)))))) / length
        if i not in stock:
            stock[i] = raw.copy()
            start += area * (raw + ice).sum()
        else:
            last, prior_ice = previous[i]
            change = raw - last
            need = np.maximum(0.0, -stock[i] - change)
            unmet += need.sum() * area
            stock[i] += np.maximum(-stock[i], change)
            debit -= area * (change + need + ice - prior_ice).sum()
        state = stock[i]
        if i > 1:
            for z, v in enumerate(link):
                state[min(z, len(state) - 1)] += v / area
        link = np.zeros_like(state)
        state[:2] += k[0] / 2
        added += area * k[0]
        for z in reversed(range(len(state))):
            s = state[z]
            supply = s - max(0.0, fc[z] - ice[z])
            if supply <= 0:
                continue
            base = z == len(state) - 1
            if base:
                v = min(86400 * kv[z], supply) / 24
            else:
                rel = (s + ice[z]) / cap[z]
                full = (rule in ("both", "donor") and rel >= 0.95) or (
                    rule in ("both", "receiver")
                    and state[z + 1] + ice[z + 1] >= 0.95 * cap[z + 1]
                )
                factor = 1 if full else max(0.002, min(1.0, rel) ** hk[z])
                v = min(
                    3600 * factor * kv[z],
                    max(0.0, cap[z + 1] - ice[z + 1] - state[z + 1]),
                )
            mobile = max(0.0, s - th[z])
            side = kh[z] * dz[z] * min(1.0, mobile / (cap[z] - th[z])) * geom
            draw = (
                min(supply, side * min(1.0, mobile / (side + v)), mobile)
                if side
                else 0.0
            )
            q = min(v, supply - draw)
            link[z] = draw * area
            state[z] -= draw
            state[z] -= q
            if base:
                bottom += q * area
            else:
                state[z + 1] += q
        sink = p[1:] - g[2:]
        actual = np.minimum(sink, state)
        state -= actual
        unmet += (sink - actual).sum() * area
        debit += actual.sum() * area
        for z in reversed(range(1, len(state))):
            limit = max(0.0, cap[z] - ice[z])
            if state[z] > limit:
                state[z - 1] += state[z] - limit
                state[z] = limit
        limit = max(0.0, cap[0] - ice[0])
        if state[0] - limit > 1.0e-6:
            returned += area * (state[0] - limit)
            state[0] = limit
        assert state.min() >= -np.spacing(cap.max())
        previous[i] = f[2::2], ice
        gap = max(gap, abs(state - f[2::2]).max())
        if (j, t, i + 1) not in batch:
            lateral += link.sum()
    end = sum(
        (state + previous[i][1]).sum() * batch[min(batch)[:2] + (i,)][b"W"][0]
        for i, state in stock.items()
    )
    area = sum(batch[min(batch)[:2] + (i,)][b"W"][0] for i in stock)
    error = start + added - end - debit - bottom - lateral - returned
    assert abs(error) <= np.finfo(float).eps * len(batch) * 32 * (
        start + added + abs(debit) + end
    )
    return [
        1000 * x / area
        for x in (start, added, debit, unmet, bottom, lateral, returned, end, error)
    ] + [1000 * gap]


def run(task):
    work, r, history = task
    home = (
        source(r) if history == "both" else work / f"{history}-{r['target']}" / r["run"]
    )
    batches = defaultdict(dict)
    with (home / (r["hill"] + ".err")).open("rb") as f:
        for line in f:
            if line[:2] not in (b"W,", b"K,", b"P,", b"G,", b"F,"):
                continue
            code, y, j, i, t, rest = line.split(b",", 5)
            if (int(y), int(j)) in DATES[r["basin"]]:
                batches.setdefault(int(y), {}).setdefault((int(j), int(t), int(i)), {})[
                    code
                ] = np.fromstring(rest, sep=",")
    assert sum(map(len, batches.values())) == len(DATES[r["basin"]]) * 24 * int(
        r["soil_cells"]
    )
    rows = []
    for year, batch in batches.items():
        for rule in RULES[:-1] if history == "both" else (history, "both"):
            rows.append([r["run"], year, history, rule, *storm(batch, rule)])
    return rows


if __name__ == "__main__":
    work = Path(sys.argv[1])
    jobs = [
        (work, r, arm) for r in selected() if r["mode"] == "D" for arm in RULES[:-1]
    ]
    with ProcessPoolExecutor(8) as pool:
        data = [row for group in pool.map(run, jobs) for row in group]
    x = pd.DataFrame(
        data,
        columns=[
            "run",
            "year",
            "history",
            "rule",
            "opening",
            "intake",
            "debit",
            "unavailable",
            "basal",
            "lateral",
            "returned",
            "closing",
            "error",
            "max_layer_difference",
        ],
    )
    x.to_csv(work / "attribute.csv", index=False, float_format="%.12g")
    print(x.query("history==rule").max_layer_difference.max())
