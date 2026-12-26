"""Use within-hour stock differences to locate the path of the Cedar storm water."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from basin import mean, save


def data(block, idx, n):
    assert all(row[0] == idx for row in block)
    t = np.array([row[1:] for row in block], float)
    assert len(t) == n
    return t


def parse(path):
    lines = [line.split(",") for line in path.read_text().splitlines()]
    # All 1.8 m Cedar columns have two 0.1 m and eight 0.2 m cells.
    assert len(lines) % 59 == 0
    for i in range(0, len(lines), 59):
        assert lines[i][0] == "P"
        year, o, area, length, _slope, ks, _suction, cap, peak, net, _dep, _low = map(
            float, lines[i][1:]
        )
        l = data(lines[i + 1 : i + 11], "L", 10)
        dz, wp, _fc, ul, opening, ice, k, latk, _threshold, rock, cpm = l.T
        assert not ice.any() and abs(dz.sum() - 1.8) < 1e-6
        h = data(lines[i + 11 : i + 35], "H", 24)
        b = data(lines[i + 35 : i + 59], "B", 24)
        assert (h[:, 0] == np.arange(24)).all() and np.array_equal(h[:, 0], b[:, 0])
        assert np.allclose(h[:, 15], b[:, 3], atol=1e-10, rtol=0)
        entry, runon, deep = h[:, 1:4].T
        pre = h[:, 4:14]  # after downward redistribution and before ET
        lat, ret = h[:, 14:16].T
        close = h[:, 16:]
        prior = np.vstack([opening, close[:-1]])
        down = (entry + runon)[:, None] - np.cumsum(pre - prior, axis=1)
        # Excess moves up before lateral withdrawal. With these unfrozen
        # columns, evaporation in the final hour debits only cell one.
        up = np.zeros_like(pre)
        for j in range(9, 0, -1):
            up[:, j - 1] = np.maximum(0, pre[:, j] + up[:, j] - ul[j])
        upper_lat = (pre[:, :2] - close[:, :2]).sum(axis=1) + up[:, 1] - ret
        upper_lat[-1] -= (pre[-1] - close[-1]).sum() - lat[-1] - ret[-1]
        assert (upper_lat >= -1e-6).all() and (upper_lat <= lat + 1e-6).all()
        # Independently check the last interface against reported deep loss.
        diff = abs(down[:, -1] - np.diff(deep, prepend=0)).max()
        assert diff < 1e-6, (path, year, o, diff)
        assert np.all(abs((pre - close).sum(axis=1)[:-1] - lat[:-1] - ret[:-1]) < 1e-6)
        base = {"hill": int(path.stem), "ofe": int(o), "year": int(year)}
        actual = close + dz * wp
        limit = ul + dz * wp
        delta = close[-1] - opening
        # Compare storage with an end member where fragments have no pores.
        dense = limit * cpm
        flags = {
            "peak_gt_ks_pct": 100 * (peak > ks),
            "return_pct": 100 * (ret.sum() > 0),
            "direct_pct": 100 * (b[:, 2].sum() > 0),
        }
        summary = dict(
            **base,
            area=area,
            length=length,
            ks=ks * 3.6e6,
            peak=peak * 3.6e6,
            room200=cap * 1000,
            net=net * 1000,
            local=b[:, 1].sum() * 1000,
            entry=entry.sum() * 1000,
            subin=runon.sum() * 1000,
            deep=deep[-1] * 1000,
            down200=down[:, 1].sum() * 1000,
            down400=down[:, 2].sum() * 1000,
            down1000=down[:, 5].sum() * 1000,
            up200=up[:, 1].sum() * 1000,
            up1600=up[:, 8].sum() * 1000,
            upper_lat=upper_lat.sum() * 1000,
            down1600=down[:, 8].sum() * 1000,
            delta200=delta[:2].sum() * 1000,
            delta200_1000=delta[2:6].sum() * 1000,
            delta1000_1600=delta[6:9].sum() * 1000,
            delta1600_1800=delta[-1] * 1000,
            delta=delta.sum() * 1000,
            lateral=lat.sum() * 1000,
            returned=ret.sum() * 1000,
            direct=b[:, 2].sum() * 1000,
            por=limit.sum() * 1000,
            dense=dense.sum() * 1000,
            soil0=(opening + dz * wp).sum() * 1000,
            over_dense0=max(0, ((opening + dz * wp).sum() - dense.sum()) * 1000),
            over_dense1=max(0, (actual[-1].sum() - dense.sum()) * 1000),
            max_error=diff * 1000,
            **flags,
        )
        hour = {
            "hour": h[:, 0] + 1,
            "local": b[:, 1] * 1000,
            "entry": entry * 1000,
            "subin": runon * 1000,
            "down200": down[:, 1] * 1000,
            "down400": down[:, 2] * 1000,
            "down1000": down[:, 5] * 1000,
            "down1600": down[:, 8] * 1000,
            "up200": up[:, 1] * 1000,
            "up1600": up[:, 8] * 1000,
            "upper_lat": upper_lat * 1000,
            "deep": np.diff(deep, prepend=0) * 1000,
            "returned": ret * 1000,
            "lateral": lat * 1000,
            "direct": b[:, 2] * 1000,
            "change": (close - prior).sum(axis=1) * 1000,
            "room200": (ul[:2] - close[:, :2]).sum(axis=1) * 1000,
            "sat400": close[:, 2] / ul[2] * 100,
        }
        yield (
            summary,
            hour,
            {
                "dz": dz * 1000,
                "opening": (opening + dz * wp) * 1000,
                "closing": actual[-1] * 1000,
                "capacity": limit * 1000,
                "k": k * 3.6e6,
                "lateral_k": latk * 3.6e6,
                "rock": rock * 100,
                "cpm": cpm * 100,
                "dense": dense * 1000,
                "down": down.sum(axis=0) * 1000,
                "up": up.sum(axis=0) * 1000,
            },
        )


def trace(work, label, ofes):
    records = []
    time = []
    layers = []
    subset = ofes.loc[(ofes.hill - 1) % 10 == 0] if label == "D-legacy" else ofes
    for i in subset.hill.unique():
        for r, h, l in parse(work / label / f"{i}.csv"):
            records.append(r)
            if i == 1:
                for j in range(24):
                    time.append(
                        dict(
                            model=label,
                            year=r["year"],
                            **{k: v[j] for k, v in h.items()},
                        )
                    )
                for j in range(10):
                    layers.append(
                        dict(
                            model=label,
                            year=r["year"],
                            cell=j + 1,
                            **{k: v[j] for k, v in l.items()},
                        )
                    )
    t = pd.DataFrame(records).sort_values(["year", "hill", "ofe"])
    u = t.merge(
        subset[
            [
                "year",
                "hill",
                "ofe",
                "depth",
                "ep",
                "top_ks",
                "original_ks",
                "area",
                "por",
                "soil0",
                "change",
                "surface",
                "lateral",
            ]
        ],
        on=["year", "hill", "ofe"],
        how="outer",
        validate="1:1",
        suffixes=("", "_wat"),
    )
    np.testing.assert_allclose(u.area, u.area_wat, rtol=1e-6)
    np.testing.assert_allclose(u.por, u.por_wat, rtol=0, atol=0.01)
    if label == "D-legacy":
        np.testing.assert_allclose(u.soil0, u.soil0_wat, rtol=0, atol=0.001)
        # Root uptake follows the last drainage step.
        assert (u.delta - u.change >= -0.001).all()
        print(label, "largest post-drain uptake mm", (u.delta - u.change).max())
        assert (u.delta - u.change <= u.ep + 0.001).all()
    u["peak_gt_source_pct"] = 100 * (u.peak > u.original_ks)
    u["peak_gt_input_pct"] = 100 * (u.peak > u.top_ks)
    u["extension_change"] = u.delta1600_1800 * (u.depth == 1600)
    u["extension_down"] = u.down1600 * (u.depth == 1600)
    u["extension_up"] = u.up1600 * (u.depth == 1600)
    return u, time, layers


def report(archive, work, out, labels):
    metrics = []
    hourly = []
    layers = []
    ofes = pd.read_parquet(work / "ofes.parquet")
    source = pd.read_csv(out / "sources.csv").set_index("source")
    ofes["original_ks"] = source.loc[ofes.source_file, "original_ks"].to_numpy()
    for label in labels:
        df, time, cells = trace(work, label, ofes)
        hourly += time
        layers += cells
        ref = pd.read_parquet(
            archive / "rain/former-limit.parquet"
            if label == "former"
            else archive / "cedar" / label / "all.parquet"
        )
        for year, g in df.groupby("year"):
            paired = g[(g.hill - 1) % 10 == 0]
            for sample, t in [("systematic", paired), ("hill1", g[g.hill == 1])] + (
                [] if label == "D-legacy" else [("basin", g)]
            ):
                end = t.groupby("hill").tail(1).copy()
                # Local terminal depths apply to the final OFE only.
                end["area"] = end.area_wat
                last = mean(end) * end.area.sum() / t.area.sum()
                m = mean(t)
                lat = last.lateral
                surf = last.direct + last.returned
                if sample == "basin":
                    j = ref.index.get_loc(
                        f"{year}-10-27" if year == 1994 else "1999-11-25"
                    )
                    for a, b in [
                        (ref.surface.iloc[j], surf),
                        (ref.lateral.iloc[j], lat),
                        (ref.soil.iloc[j - 1], m.soil0),
                    ]:
                        np.testing.assert_allclose(a, b, atol=0.001, rtol=0)
                elif label == "D-legacy":
                    np.testing.assert_allclose(
                        [surf, lat], [m.surface, m.lateral_wat], rtol=0, atol=0.001
                    )
                metrics.append(
                    dict(
                        model=label,
                        sample=sample,
                        year=year,
                        hills=len(end),
                        ofes=len(t),
                        area_m2=t.area.sum(),
                        outlet_direct=last.direct,
                        outlet_return=last.returned,
                        outlet_lateral=lat,
                        worst_mm=t.max_error.max(),
                        **m.drop(
                            [
                                "hill",
                                "ofe",
                                "year",
                                "area",
                                "area_wat",
                                "por_wat",
                                "soil0_wat",
                                "change",
                                "surface",
                                "lateral_wat",
                                "max_error",
                                "depth",
                                "ep",
                                "top_ks",
                            ]
                        ).to_dict(),
                    )
                )
    save(out, "paths", metrics)
    save(out, "hours", hourly)
    save(out, "layers", layers)


if __name__ == "__main__":
    report(*map(Path, sys.argv[1:4]), sys.argv[4:])
