"""Check WBT paths, deck and joins. python -B audit.py FRESH SCRATCH RUSE."""

import itertools
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import rasterio
from profiles import mean, parse, real

D8 = dict(
    zip(
        [1, 2, 4, 8, 16, 32, 64, 128],
        [(-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0)],
    )
)


def simplify(x, s, i, j):
    # Peridot support/douglas_peucker.rs, perpendicular distance in (x/L, S)
    if j > i + 1:
        dx, dy = x[j] - x[i], s[j] - s[i]
        distances = abs(
            dy * x[i + 1 : j] - dx * s[i + 1 : j] + x[j] * s[i] - s[j] * x[i]
        ) / np.hypot(dx, dy)
        k = distances.argmax()
        if distances[k] > 0.01:
            mid = i + 1 + k
            return simplify(x, s, i, mid)[:-1] + simplify(x, s, mid, j)
    return [i, j]


def table(folder):
    return (
        duckdb.read_parquet(str(folder / "watershed/channels.parquet"))
        .df()
        .set_index("topaz_id", verify_integrity=True)
    )


def grid(path):
    with rasterio.open(path) as src:
        return src.read(1)


def crosscheck(fresh, root):
    g = fresh / "geometry"
    d = fresh / "input/straightforward-periodical"
    deck = root / "base/runs"
    w = g / "dem/wbt"
    a = pd.read_table(w / "netw.tsv").set_index("topaz_id", verify_integrity=True)
    b = pd.read_table(d / "dem/wbt/netw.tsv").set_index("topaz_id")
    assert a.drop(columns="areaup").equals(b.drop(columns="areaup"))
    assert (a.areaup != b.areaup).all()
    for name in ["dem", "wbt/subwta", "wbt/flovec", "wbt/fvslop", "wbt/relief"]:
        np.testing.assert_array_equal(
            grid(g / f"dem/{name}.tif"), grid(d / f"dem/{name}.tif")
        )
    dem = grid(g / "dem/dem.tif")
    z, ids, fv, flow = [
        grid(w / f"{f}.tif") for f in ["relief", "subwta", "fvslop", "flovec"]
    ]
    meta, old = table(g), table(d)
    rows = json.loads((g / "watershed/channels.geojson").read_text())["features"]
    with rasterio.open(g / "dem/dem.tif") as ref:
        paths = {
            r["properties"]["topaz_id"]: [
                ref.index(*p) for p in r["geometry"]["coordinates"]
            ]
            for r in rows
        }
    assert len(a) == len(paths) == len(meta) == len(old) == 325
    lines = (deck / "pw0.slp").read_text().splitlines()
    structure = (deck / "pw0.str").read_text().splitlines()[1:]
    files = [
        (folder / "watershed/slope_files/channels.slp").read_text().splitlines()
        for folder in [d, g]
    ]
    assert len(lines) == 2 + 3 * len(structure) == 977
    assert all(
        (deck / f"pw0.{ext}").read_bytes()
        == (fresh / f"rust-width/runs/pw0.{ext}").read_bytes()
        for ext in ["str", "slp"]
    )
    order = old.wepp_id.astype(int)
    cross = {r.id: order[t] for t, r in a.iterrows()}
    precision = lines.copy()
    output = []
    for i, t in enumerate(sorted(a.index, reverse=True)):
        e, r, p = order[t], a.loc[t], paths[t]
        assert e == 626 + i and old.at[t, "chn_enum"] == i + 1
        parents = sorted(
            cross[v] for v in [r.inflow0_id, r.inflow1_id, r.inflow2_id] if v >= 0
        )
        assert parents == sorted(int(v) for v in structure[i].split()[4:7] if v != "0")
        assert all(parent < e for parent in parents)
        us, ds = (r.us_x, r.us_y), (r.ds_x, r.ds_y)
        assert p[0] == us and set(p) == set(zip(*np.where(ids == t)))
        downstream = 0 if r.is_outlet else order[int(ids[ds])]
        if downstream:
            assert downstream > e and paths[int(ids[ds])][0] == ds
            assert e in map(int, structure[downstream - 626].split()[4:7])
        path = p + [ds] if downstream else p
        assert path[-1] == ds
        for u, v in itertools.pairwise(path):
            assert tuple(np.subtract(v, u)) == D8[flow[u]] and z[u] > z[v], (t, u, v)
        spacing = 30 * np.linalg.norm(np.diff(path, axis=0), axis=1)
        drop = z[us] - z[ds]
        assert max(
            abs(r.length_m - spacing.sum()),
            abs(z[us] - r.us_z),
            abs(z[ds] - r.ds_z),
            abs(drop - r.drop_m),
        ) <= 0.0005 + np.spacing(z[us]), (
            t,
            spacing.sum() - r.length_m,
            z[us] - r.us_z,
            z[ds] - r.ds_z,
            drop - r.drop_m,
        )
        for u in p:
            dr, dc = D8[flow[u]]
            v = u[0] + dr, u[1] + dc
            assert fv[u] == np.float32((z[u] - z[v]) / (30 * np.hypot(dr, dc)))
        raw = np.array([fv[u] for u in p], dtype=float)
        dist = np.r_[0, np.cumsum(spacing[: len(p) - 1])]
        if len(p) == 1:
            dist, raw = np.array([0.0, 30.0]), raw.repeat(2)
        assert abs(dist[-1] - meta.at[t, "length"]) <= len(p) * np.spacing(dist[-1])
        x = dist / dist[-1]
        keep = simplify(x, raw, 0, len(x) - 1) if len(x) > 3 else list(range(len(x)))
        k = 2 + 3 * i
        length, xp, s = parse(lines, i)
        assert all(f[k + 1 : k + 3] == lines[k + 1 : k + 3] for f in files)
        aspect, width, elevation, rank = files[1][k].split()
        assert int(rank) == r.order and float(width) == round(meta.at[t, "width"], 1)
        assert float(elevation) == round(meta.at[t, "elevation"], 1)
        assert list(map(float, lines[k].split())) == [
            float(aspect) % 360,
            max(0.305, float(width)),
        ]
        assert length == round(dist[-1], 1)
        assert np.array_equal(xp, [round(float(v), 4) for v in x[keep]]), t
        assert np.array_equal(s, [round(float(v), 4) for v in raw[keep]]), t
        gradient = real(xp, s)
        # Recover only an erased positive mean, keeping retained stations.
        # This diagnostic makes no assertion about the physical origin of the slope.
        if real(xp, raw[keep]) > 0 >= gradient:
            precision[k + 2] = (
                " ".join(
                    f"{u:.4f}, {v:.12g}" for u, v in zip(xp, raw[keep], strict=True)
                )
                + " "
            )
            _, xx, ss = parse(precision, i)
            assert real(xx, ss) == real(xp, raw[keep])
        output.append(
            {
                "element": e,
                "channel": i + 1,
                "topaz": t,
                "down": downstream,
                "order": r.order,
                "cells": len(p),
                "points": len(xp),
                "width_m": max(0.305, float(width)),
                "node_m": spacing.sum(),
                "owned_m": dist[-1],
                "deck_m": length,
                "raw_fall": dem[us].item() - dem[ds].item(),
                "node_fall": drop,
                "owned_fall": z[us] - z[p[-1]],
                "scalar": meta.at[t, "slope_scalar"],
                "full_fall": dist[-1] * mean(x, raw),
                "simple_fall": dist[-1] * mean(x[keep], raw[keep]),
                "printed_fall": length * mean(xp, s),
                "mean": gradient,
                "routing": gradient if gradient > 0 else np.float32(1e-4).item(),
                "soil": gradient if gradient > 0 else np.float32(1e-6).item(),
                "zeroed": sum((raw[keep] > 0) & (s == 0)),
            }
        )
    (root / "precision.slp").write_text("\n".join(precision) + "\n")
    pd.DataFrame(output).to_csv(root / "audit.csv", index=False, float_format="%.12g")


def independent(project):
    meta = table(project)
    runs = project / "wepp/runs"
    lines = (runs / "pw0.slp").read_text().splitlines()
    source = (project / "watershed/slope_files/channels.slp").read_text().splitlines()
    flat = []
    for t, row in meta.iterrows():
        i = int(row.chn_enum) - 1
        assert row.wepp_id == i + 59
        assert source[3 + 3 * i : 5 + 3 * i] == lines[3 + 3 * i : 5 + 3 * i]
        length, x, s = parse(lines, i)
        assert length == round(row.length, 1)
        if real(x, s) <= 0:
            flat.append(t)
    assert flat == [54]
    folder = project / "dem/topaz"
    mask = grid(folder / "SUBWTA.ARC") == 54
    slope, relief, flow = [
        grid(folder / f"{f}.ARC")[mask] for f in ["FVSLOP", "RELIEF", "FLOVEC"]
    ]
    assert mask.sum() == 4 and (slope == 0).all() and (flow == 7).all()
    assert np.all(np.diff(np.argwhere(mask), axis=0) == [1, -1])
    assert np.isclose(
        np.ptp(relief.astype("f")) / meta.at[54, "length"],
        meta.at[54, "slope_scalar"],
        atol=0,
    )
    print("TOPAZ", len(meta), flat, relief)


if __name__ == "__main__":
    fresh, root, project = map(Path, sys.argv[1:])
    crosscheck(fresh, root)
    independent(project)
