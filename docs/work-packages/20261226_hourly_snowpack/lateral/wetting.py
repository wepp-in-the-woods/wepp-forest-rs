"""Reconstruct donor, target and drainage from actual hourly column operations."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from run_links import IDS

EVENTS = {"cedar": {(1994, 299), (1994, 300), (1999, 329)}, "blackwood": {(1997, 1)}}


def read(path, b, m, arm, hill):
    steps = {}
    for line in path.read_text().splitlines():
        if not line.startswith(("W,", "P,", "F,", "L,")):
            continue
        kind, y, j, i, h, *items = line.split(",")
        key = tuple(map(int, (y, j, i, h)))
        if key[:2] in EVENTS[b]:
            rec = steps.setdefault(key, {})
            assert kind not in rec
            rec[kind] = np.array(items, float)
    records = []
    layers = []
    count = max(k[2] for k in steps)
    assert len(steps) == count * 24 * len(EVENTS[b])
    for (y, j, i, h), r in sorted(steps.items()):
        area, combined, incoming = r["W"][:3]
        st, ice, fc, th, ul = r["W"][3:].reshape(-1, 5).T
        deep = r["P"][0]
        post = r["P"][1:]
        lat, ret = r["F"][:2]
        close, draw = r["F"][2:].reshape(-1, 2).T
        assert abs(lat - draw.sum()) < 1e-7
        n = len(draw)
        recipient = np.zeros(n)
        if i > 1:
            sender = steps[y, j, i - 1, h]
            volumes = sender["F"][3::2] * sender["W"][0]
            np.add.at(recipient, np.minimum(np.arange(len(volumes)), n - 1), volumes)
            np.testing.assert_allclose(incoming, recipient.sum(), rtol=4e-6, atol=1e-12)
            if incoming > 0.0:
                np.testing.assert_allclose(
                    r["L"],
                    [
                        incoming,
                        incoming,
                        volumes[n:].sum(),
                        volumes[:2].sum(),
                        recipient[-1],
                    ],
                    rtol=4e-6,
                    atol=1e-12,
                )
        else:
            assert incoming == 0.0
        fallback = r["L"][2] if incoming else 0.0
        # Locations of actual draw, after upward redistribution and before uptake.
        direct = combined - incoming / area
        supply = recipient / area if arm == "same" else np.zeros(n)
        supply[:2] += (direct if arm == "same" else combined) / 2
        transfer = (st + supply - post).cumsum()
        if m == "D":
            assert abs(transfer[-1] - deep) < 1e-8
        meta = {
            "basin": b,
            "mode": m,
            "arm": arm,
            "hill": hill,
            "ofe": i,
            "year": y,
            "julian": j,
            "hour": h + 1,
        }
        # Reverse the logged draw and surface spill. Eligibility tests use
        # the pre-withdrawal liquid below each layer and a strict full store.
        stock = close + draw
        stock[0] += ret
        # W printed float32 thresholds as shortest round-tripping strings.
        # Recover exact stored widths and thresholds before comparing.
        limit = ul.astype("float32").astype(float)
        threshold = th.astype("float32").astype(float)
        supported = np.r_[stock[1:] >= limit[1:], True]
        excess = np.maximum(stock - threshold, 0)
        records.append(
            dict(
                **meta,
                area=area,
                external=direct * area,
                internal=incoming,
                below=recipient[2:].sum(),
                fallback=fallback,
                upper_draw=draw[:2].sum() * area,
                lower_draw=draw[2:].sum() * area,
                bottom_draw=draw[-1] * area,
                return_flow=ret * area,
                terminal_return=ret * area * (i == count),
                final_side=lat * area * (i == count),
                deep=deep * area,
                active_area=area * (lat > 0.0),
                ice=ice.sum() * area,
                room=((ul - st - ice).sum()) * area,
                unsupported_area=area * bool(np.any((excess > 0) & ~supported)),
                blocked_stock=area * excess[~supported].sum(),
                supported_stock=area * excess[supported].sum(),
                upper_room=((ul - st - ice)[:2].sum()) * area,
            )
        )
        if hill == 1 and m == "D" and arm == "top" and b == "cedar":
            assert count == 1 and not ice.any()
            for k in range(n):
                layers.append(
                    dict(
                        **meta,
                        layer=k + 1,
                        bottom_mm=100 if k == 0 else k * 200,
                        opening=st[k],
                        input=supply[k],
                        fc=fc[k],
                        threshold=th[k],
                        limit=ul[k],
                        downward=transfer[k],
                        before_drain=post[k],
                        lateral=draw[k],
                        after_drain=close[k],
                    )
                )
    return records, layers


def main(work, out):
    records = []
    layers = []
    links = []
    for b, ids in IDS.items():
        for m in "DS":
            for arm in ["top", "same"]:
                for i in ids:
                    a, z = read(work / b / f"{m}-{arm}/{i}.err", b, m, arm, i)
                    if m == "D" and arm == "top":
                        n = max(r["ofe"] for r in a)
                        path = work / b / f"D-top/hills/{i}/interchange/H.wat.parquet"
                        batch = next(
                            pq.ParquetFile(path).iter_batches(
                                batch_size=n, columns=["OFE", "ProfileDepth", "Area"]
                            )
                        )
                        indices, depth, area = [col.to_numpy() for col in batch.columns]
                        assert np.array_equal(indices, np.arange(1, n + 1))
                        for j in range(1, n):
                            links.append(
                                [
                                    b,
                                    i,
                                    j,
                                    j + 1,
                                    round(depth[j - 1]),
                                    round(depth[j]),
                                    area[j - 1],
                                    area[j],
                                ]
                            )
                    records += a
                    layers += z
    inventory = pd.DataFrame(
        links,
        columns=[
            "basin",
            "hill",
            "sender",
            "receiver",
            "sender_mm",
            "receiver_mm",
            "sender_m2",
            "receiver_m2",
        ],
    )
    assert (
        len(inventory) == 103 and (inventory.sender_mm == inventory.receiver_mm).all()
    )
    inventory.to_csv(out / "links.csv", index=False, float_format="%.10g")
    raw = pd.DataFrame(records)
    assert not raw.ice.any()
    cols = ["basin", "mode", "arm", "year", "julian"]
    keys = cols + ["hour"]
    x = raw.drop(columns=["hill", "ofe"]).groupby(keys).sum()
    area = x.pop("area")
    x = x.div(area, axis=0) * 1000
    x["active_area"] /= 10
    x["unsupported_area"] /= 10
    x.reset_index().to_csv(out / "hours.csv", index=False, float_format="%.10g")
    totals = x.groupby(level=cols).sum()
    for c in ["room", "upper_room", "ice"]:
        totals[c] = x.groupby(level=cols)[c].first()
    for col in ["active_area", "unsupported_area", "blocked_stock", "supported_stock"]:
        totals[col] = x.groupby(level=cols)[col].max()
    totals.reset_index().to_csv(
        out / "transfers.csv", index=False, float_format="%.10g"
    )
    y = pd.DataFrame(layers)
    y.loc[:, "opening":] *= 1000
    y.to_csv(out / "layers.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
