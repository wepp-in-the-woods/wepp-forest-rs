"""Audit daily link stocks and reconstruct eligible draw from event-hour records."""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from replay_panel import ARMS, IDS
from wetting import EVENTS

# isort: split
# replay_panel imports the N5 readers through the prior lateral study.
from hills import calendar


def queues(work, out):
    rows = []
    for b, ids in IDS.items():
        dates = calendar(b)
        for m in "DS":
            for k in ("both", "wait"):
                x = work / b / f"{m}-{k}"
                prefix = work / "daily" / b / x.name
                audit = pd.read_csv(prefix / "audit.csv").set_index("hill")
                series = np.zeros((len(dates), 4))
                gap = 0.0
                for i in ids:
                    n = int(audit.loc[i, "ofes"]) - 1
                    if not n:
                        continue
                    with (x / f"{i}.err").open() as f:
                        data = np.loadtxt(
                            (line[2:] for line in f if line.startswith("Q,")),
                            delimiter=",",
                        ).reshape(len(dates), n, 7)
                    assert (data[:, :, 0] == dates.year.to_numpy()[:, None]).all()
                    assert (
                        data[:, :, 1] == dates.day_of_year.to_numpy()[:, None]
                    ).all()
                    assert (data[:, :, 2] == np.arange(1, n + 1)).all()
                    assert (
                        not data[0, :, 3].any()
                        and (data[1:, :, 3] == data[:-1, :, 6]).all()
                    )
                    assert (data[:, :, 3:] >= 0).all()
                    net = data[:, :, 3] + data[:, :, 4] - data[:, :, 5] - data[:, :, 6]
                    bound = data[:, :, 3:].sum(axis=2) * np.finfo(float).eps * 24 * 10
                    assert (abs(net) <= bound).all()
                    gap = max(gap, abs(net).max())
                    series += data[:, :, 3:].sum(axis=1)
                series *= 1000 / audit.area.sum()
                opening, sent, arrived, close = series.T
                land = pd.read_parquet(prefix / "land.parquet")
                remainder = land.land_remainder - (close - opening)
                rows.append(
                    {
                        "basin": b,
                        "mode": m,
                        "arm": k,
                        "link_days": len(dates) * (audit.ofes - 1).sum(),
                        "max_gap_m3": gap,
                        "sent": sent.sum(),
                        "received": arrived.sum(),
                        "peak_close": close.max(),
                        "peak_date": dates[close.argmax()].date(),
                        "final_close": close[-1],
                        "land_remainder": remainder.sum(),
                    }
                )
    pd.DataFrame(rows).to_csv(out / "transit.csv", index=False, float_format="%.12g")


def factors(path):
    # The panel uses 97.5 slope files. Independently integrate each slope
    # and evaluate sin(atan(s)) as s / sqrt(1+s²).
    tokens = iter(path.read_text().replace(",", " ").split())
    assert next(tokens) == "97.5"
    n = int(next(tokens))
    next(tokens)
    next(tokens)
    scale = {}
    for o in range(1, n + 1):
        points = int(next(tokens))
        length = float(next(tokens))
        xy = np.array(
            [(float(next(tokens)), float(next(tokens))) for _ in range(points)]
        )
        x, y = xy.T
        s = np.sum(np.diff(x) * (y[1:] + y[:-1]) / 2) / x[-1]
        assert s > 0
        scale[o] = 3600 * s / np.hypot(1, s) / length
    assert next(tokens, None) is None
    return scale


def snapshots(path, b, arm, i):
    scale = factors(path.parent / f"runs/p{i}.slp")
    steps = {}
    props = defaultdict(list)
    with path.open() as f:
        for line in f:
            if line.startswith("CELL,"):
                _, o, c, dz, ks, lat, *_ = line.split(",")
                props[int(o) + 1].extend([(dz, lat)] * (2 if int(c) == 0 else 1))
            if not line.startswith(("W,", "F,")):
                continue
            k, y, j, o, h, *x = line.split(",")
            if (int(y), int(j)) in EVENTS[b]:
                steps.setdefault((int(y), int(j), int(o), int(h)), {})[k] = np.array(
                    x, float
                )
    assert len(steps) == 24 * len(props) * len(EVENTS[b])
    rows = []
    prior = {}
    for (y, j, o, h), r in sorted(steps.items()):
        _st, ice, _fc, th, ul = r["W"][3:].reshape(-1, 5).T
        assert not ice.any()
        area = r["W"][0]
        th = th.astype(np.float32).astype(float)
        ul = ul.astype(np.float32).astype(float)
        dz, ks = np.array(props[o], np.float32).astype(float).T
        lat, up = r["F"][:2]
        closing, draw = r["F"][2:].reshape(-1, 2).T
        stock = closing + draw
        stock[0] += up
        supported = np.r_[stock[1:] >= ul[1:], True]
        active = (stock > th) & supported
        above = stock > th
        parts = ks * dz * np.clip((stock - th) / (ul - th), 0, 1)
        permitted = parts * supported
        eligible = permitted.sum()
        assert abs(draw.sum() - lat) < 1e-10
        if lat > 0:
            assert eligible > 0
        # Counterfactual allocation at the recorded state. The spill pass
        # uses remaining water and the existing top-down order.
        free = np.maximum(stock - th, 0) * supported
        check = min(free.sum(), eligible * scale[o])
        ungated = min(np.maximum(stock - th, 0).sum(), parts.sum() * scale[o])
        weighted = (
            np.minimum(free, lat * permitted / eligible)
            if eligible
            else np.zeros_like(stock)
        )
        left = max(0.0, lat - weighted.sum())
        cap = free - weighted
        weighted += np.minimum(cap, np.maximum(left - np.r_[0, cap.cumsum()[:-1]], 0))
        expected = (
            weighted
            if arm in ("both", "share")
            else np.minimum(free, np.maximum(lat - np.r_[0, free.cumsum()[:-1]], 0))
        )
        discrepancy = abs(expected - draw).sum()
        switches = 0
        if h:
            switches = ((prior[o] != supported) & above).sum()
        prior[o] = supported
        rows.append(
            {
                "basin": b,
                "arm": arm,
                "hill": i,
                "year": y,
                "julian": j,
                "hour": h + 1,
                "area": area,
                "ofe": o,
                "active": active.sum(),
                "switches": switches,
                "multi": area * lat * (sum(active) > 1),
                "total": area * lat,
                "terminal": area * lat * (o == len(props)),
                "upper": area * draw[:2].sum(),
                "bottom": area * draw[-1],
                "reallocated": area * abs(draw - weighted).sum() / 2,
                "unrestricted": area * ungated,
                "unrestricted_last": area * ungated * (o == len(props)),
                "flux_gap_mm": abs(lat - check) * 1000,
                "worst_mm": discrepancy * 1000,
                "open_k": area * parts.sum(),
                "admitted_k": area * eligible,
            }
        )
    return rows


def events(prior, work, out):
    rows = []
    for b, ids in IDS.items():
        for arm in ["same", *ARMS]:
            root = prior if arm == "same" else work
            for i in ids:
                rows += snapshots(root / b / f"D-{arm}/{i}.err", b, arm, i)
    df = pd.DataFrame(rows)
    keys = ["basin", "arm", "year", "julian"]
    g = df.groupby(keys)
    days = (
        g[
            [
                "unrestricted",
                "unrestricted_last",
                "multi",
                "total",
                "terminal",
                "upper",
                "bottom",
                "reallocated",
            ]
        ]
        .sum()
        .div(g.area.sum() / 24, axis=0)
        * 1000
    )
    days["worst_mm"] = g.worst_mm.max()
    days["flux_gap_mm"] = g.flux_gap_mm.max()
    days["switches"] = g.switches.sum()
    days["transmissivity_fraction"] = g.admitted_k.sum() / g.open_k.sum()
    days.reset_index().to_csv(out / "draws.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    prior, work, out = map(Path, sys.argv[1:4])
    if len(sys.argv) == 4:
        queues(work, out)
    events(prior, work, out)
