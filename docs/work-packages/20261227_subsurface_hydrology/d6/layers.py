"""Rebuild each native contact ledger from accepted flux diagnostics, before reaggregation."""

import csv
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from results import save


def reduce_one(base):
    grid, b, h, mode, arm = base.parts[-5:]
    assert mode == "D"
    # Each opening and each closing record is tagged by column and hour.
    records = {}
    boxes = defaultdict(list)
    for r in csv.reader((base / "err").open()):
        if not r or r[0] not in {"W", "K", "P", "G", "X", "F", "ROOT"}:
            continue
        if r[0] == "ROOT":
            y, j, i = map(int, r[1:4])
            root = np.asarray(r[13:], float).reshape(-1, 7)
            boxes[y, j, i].append(root)
            continue
        y, j, i, t = map(int, r[1:5])
        key = (y, j, i, t)
        if r[0] == "W":
            records[key] = {}
        parts = records[key]
        parts[r[0]] = np.array(r[5:], float)
        if r[0] == "F":
            assert len(parts) == 6
            boxes[y, j, i].append((t, records.pop(key)))
    assert not records and boxes
    rows = []
    side = {}
    credit = {}
    max_gap = 0.0
    for (y, j, i), items in sorted(boxes.items()):
        assert len(items) == 25
        root = items[-1]
        when = date(y, 1, 1) + timedelta(days=j - 1)
        assert [r[0] for r in items[:-1]] == list(range(24))
        dz = root[:, 0]
        ends = np.round(dz.cumsum() * 1000).astype(int)
        top = np.r_[0, ends[:-1]]
        length = len(dz)
        draw = root[:, 1] - root[:, 2]
        assert np.min(draw) >= 0
        for t, p in items[:-1]:
            opening, ice, fc, _, ul = p["W"][3:].reshape(-1, 5).T
            area, total, inflow = p["W"][:3]
            local = total - inflow / area
            bottom = p["P"][0]
            down, received, request, up, switch = p["X"].reshape(-1, 5).T
            close, withdrawal = p["F"][2:].reshape(-1, 2).T
            soil = p["P"][1:] - p["G"][2:]
            ret = p["F"][1]
            assert len(close) == length and area > 0
            assert np.array_equal(dz, p["K"][1:].reshape(-1, 6)[:, 1])
            assert min(down.min(), received.min(), withdrawal.min(), up.min(), ret) >= 0
            # Liquid across the column between intake and the end of the hour.
            local_by_layer = np.zeros(length)
            local_by_layer[0] = local * dz[0] / (dz[0] + dz[1])
            local_by_layer[1] = local - local_by_layer[0]
            gap = (
                opening
                + local_by_layer
                + received
                + np.r_[0, down[:-1]]
                + np.r_[up[1:], 0]
                - down
                - up
                - withdrawal
                - soil
                - close
            )
            gap[0] -= ret
            err = max(
                abs(down[-1] - bottom),
                abs(received.sum() - inflow / area),
                abs(withdrawal.sum() - p["F"][0]),
                abs(gap).max(),
            )
            max_gap = max(max_gap, err)
            bound = (
                (64 + 16 * length)
                * np.finfo(float).eps
                * (
                    opening.sum()
                    + abs(total)
                    + received.sum()
                    + down.sum()
                    + up.sum()
                    + close.sum()
                )
            )
            assert err <= bound, (base, when, i, t, err, bound)
            side[y, j, i, t] = withdrawal.sum() * area
            credit[y, j, i, t] = inflow
            if t == 23:
                np.testing.assert_allclose(close, root[:, 1], rtol=0, atol=0)
            for k in range(length):
                rows.append(
                    (
                        str(when),
                        i,
                        t + 1,
                        area,
                        int(top[k]),
                        int(ends[k]),
                        opening[k],
                        ice[k],
                        fc[k],
                        ul[k],
                        local_by_layer[k],
                        received[k],
                        request[k],
                        withdrawal[k],
                        down[k] if k + 1 < length else 0,
                        up[k + 1] if k + 1 < length else 0,
                        bottom if k + 1 == length else 0,
                        ret if not k else 0,
                        soil[k],
                        draw[k] if t == 23 else 0,
                        close[k] - (draw[k] if t == 23 else 0),
                        int(switch[k]),
                    )
                )
    assert len(side) == 24 * len(boxes)
    worst_link = 0
    for (y, j, i, t), v in credit.items():
        prev = side.get((y, j, i - 1, t), 0.0)
        worst_link = max(worst_link, abs(prev - v))
        assert (
            abs(prev - v)
            <= (10 * 16 * 4) * np.finfo(float).eps * (prev + v) + np.finfo(float).tiny
        ), (y, j, i, t, prev, v)
    df = pd.DataFrame(
        rows,
        columns=[
            "date",
            "cell",
            "hour",
            "area",
            "top",
            "bottom",
            "opening",
            "ice",
            "fc",
            "ul",
            "intake",
            "received",
            "request",
            "lateral",
            "down",
            "up",
            "basal",
            "returned",
            "soil_evap",
            "root",
            "closing",
            "trigger",
        ],
    )
    fields = [
        "opening",
        "ice",
        "fc",
        "ul",
        "intake",
        "received",
        "request",
        "lateral",
        "down",
        "up",
        "basal",
        "returned",
        "soil_evap",
        "root",
        "closing",
    ]
    df[fields] *= 1000
    df.to_parquet(base / "layers.parquet", index=False)
    totals = df.groupby(["date", "cell", "top", "bottom"], sort=False)
    q = totals[fields[4:-1]].sum()
    q["opening"] = totals.opening.first()
    q["closing"] = totals.closing.last()
    q["area"] = totals.area.first()
    q["ice"] = totals.ice.first()
    q["switch_hours"] = (
        df.trigger.between(1, 3)
        .groupby([df.date, df.cell, df.top, df.bottom], sort=False)
        .sum()
    )
    summary = q.reset_index().assign(grid=grid, basin=b, hill=int(h), arm=arm)
    return summary, {
        "grid": grid,
        "basin": b,
        "hill": int(h),
        "arm": arm,
        "columns": df.cell.max(),
        "days": df.date.nunique(),
        "layer_hours": len(df),
        "worst_m": max_gap,
        "link_m3": worst_link,
    }


def main(w):
    dirs = [
        p.parent
        for g in ["source", "fine"]
        for p in sorted((w / g).glob("*/*/D/*/layers"))
        if (p.parent / "exit").is_file()
        and (p.parent / "exit").read_text().strip() == "0"
    ]
    with ProcessPoolExecutor(4) as pool:
        parts = list(pool.map(reduce_one, dirs))
    save(pd.DataFrame([v[1] for v in parts]), w / "closure.csv")
    df = pd.concat([v[0] for v in parts], ignore_index=True)
    df.to_parquet(w / "layers.parquet", index=False)
    keys = ["grid", "basin", "hill", "arm", "date", "top", "bottom"]
    df["toe"] = df.lateral.where(
        df.cell == df.groupby(["grid", "basin", "hill"]).cell.transform("max"), 0
    )
    fields = [
        "opening",
        "closing",
        "ice",
        "intake",
        "received",
        "request",
        "lateral",
        "down",
        "up",
        "basal",
        "returned",
        "soil_evap",
        "root",
        "toe",
    ]
    df[fields] = df[fields].mul(df.area, axis=0)
    df["total_area"] = df.groupby(
        ["grid", "basin", "hill", "arm", "date", "cell"]
    ).area.transform("first")
    area = (
        df.drop_duplicates(["grid", "basin", "hill", "arm", "date", "cell"])
        .groupby(keys[:5])
        .area.sum()
    )
    combined = df.groupby(keys)[fields + ["area"]].sum().reset_index()
    combined = combined.merge(area.rename("hill_area").reset_index(), on=keys[:5])
    combined[fields + ["area"]] = combined[fields + ["area"]].div(
        combined.hill_area, axis=0
    )
    save(combined, w / "contacts.csv")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
