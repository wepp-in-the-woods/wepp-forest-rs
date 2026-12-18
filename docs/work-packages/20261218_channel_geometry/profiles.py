"""Manual Blackwood study. Usage: python profiles.py FRESH SCRATCH B22_TILE."""

import hashlib
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import transform
from rasterio.windows import Window


def parse(lines, i):
    k = 2 + i * 3
    n, length = lines[k + 1].split()
    pairs = np.fromstring(lines[k + 2].replace(",", " "), sep=" ").reshape(-1, 2)
    x, s = pairs.T
    assert len(x) == int(n) and x[0] == 0 and x[-1] == 1 and (np.diff(x) > 0).all()
    return float(length), x, s


def mean(x, s):
    return np.dot(np.diff(x), (s[1:] + s[:-1]) / 2) / x[-1]


def real(x, s):
    x, s = x.astype("f"), s.astype("f")
    terms = np.diff(x) * (s[:-1] + s[1:]) / 2
    return float(np.add.accumulate(terms[::-1])[-1] / x[-1])


def sample(dem, src, node, radius):
    east, north = dem.xy(*node)
    x, y = transform(dem.crs, src.crs, [east], [north])
    i, j = src.index(x[0], y[0])
    side = radius * 2 + 1
    z = src.read(1, window=Window(j - radius, i - radius, side, side), masked=True)
    assert z.shape == (side, side) and not np.ma.getmaskarray(z).any()
    d = np.arange(-radius, radius + 1)
    rows, cols = np.where(np.hypot(d[:, None], d) <= radius)
    mask = set(zip(rows + i - radius, cols + j - radius))
    return float(z[rows, cols].min()), mask


def rebuild(drops, parents, path, levels):
    """Fix both ends. Transfer relative relief to the original path fall."""
    assert all(a in parents[b] for a, b in itertools.pairwise(path))
    before = np.cumsum([0.0] + [drops[e] for e in path])
    relief = levels[0] - np.asarray(levels)
    assert (np.diff(relief) > 0).all()
    after = relief * (before[-1] / relief[-1])
    shift = before - after  # rise of each junction, positive upwards
    changes = dict(zip(path, np.diff(after)))
    for i in range(1, len(path)):
        for trib in parents[path[i]] - {path[i - 1]}:
            changes[trib] = drops[trib] - shift[i]
            assert changes[trib] > 0
    return changes


def write(root, lines, profiles, case, changes):
    copy = lines.copy()
    for e, grade in changes.items():
        i, _length, x, _ = profiles[e]
        copy[4 + 3 * i] = " ".join(f"{v:.4f}, {grade:.12g}" for v in x) + " \n"
        _, u, s = parse(copy, i)
        assert np.isclose(real(u, s), grade, rtol=len(u) * np.finfo("f").eps, atol=0)
    (root / f"{case}.slp").write_text("".join(copy))


def main(fresh, root, tile):
    assert hashlib.sha256(tile.read_bytes()).hexdigest() == (
        "b8c08b63449d01b9f2b208a3b9b62d5a576a8f6d76b505feb7d926c90f8a6554"
    )
    geo = fresh / "geometry"
    runs = root / "base/runs"
    lines = (runs / "pw0.slp").read_text().splitlines(True)
    net = pd.read_table(geo / "dem/wbt/netw.tsv").sort_values(
        "topaz_id", ascending=False
    )
    net.index = range(626, 951)
    structure = (runs / "pw0.str").read_text().splitlines()[1:]
    parents = {
        e: set(map(int, line.split()[4:7])) - {0}
        for e, line in zip(net.index, structure, strict=True)
    }
    profiles = {e: (i, *parse(lines, i)) for i, e in enumerate(net.index)}
    drops = {e: length * mean(x, s) for e, (_, length, x, s) in profiles.items()}
    noop = lines.copy()
    for i, _, x, s in profiles.values():
        noop[4 + 3 * i] = "".join(f"{a:.4f}, {b:.4f} " for a, b in zip(x, s)) + "\n"
    assert lines == noop
    (root / "noop.slp").write_text("".join(noop))
    stem = list(net[net.order == 5].index)
    results = []
    with rasterio.open(geo / "dem/dem.tif") as dem, rasterio.open(tile) as src:
        assert dem.crs.to_epsg() == 32610 and src.crs.to_epsg() == 26910
        assert dem.res == (30, 30) and src.res == (1, 1)
        for radius in [15, 30]:
            connected = {}
            for focus in [840, 858, 910]:
                j = stem.index(focus)
                path = stem[j - 1 : j + 2]
                nodes = [(net.at[e, "us_x"], net.at[e, "us_y"]) for e in path]
                nodes.append((net.at[path[-1], "ds_x"], net.at[path[-1], "ds_y"]))
                levels, disks = zip(*(sample(dem, src, n, radius) for n in nodes))
                changes = rebuild(drops, parents, path, levels)
                grades = {e: fall / profiles[e][1] for e, fall in changes.items()}
                assert not connected.keys() & grades.keys()
                connected.update(grades)
                for e in changes:
                    k = path.index(e) if e in path else None
                    overlap = len(disks[k] & disks[k + 1]) if k is not None else None
                    results.append(
                        {
                            "radius": radius,
                            "focus": focus,
                            "element": e,
                            "stem": e in path,
                            "overlap": overlap,
                            "old_m": drops[e],
                            "new_m": changes[e],
                            "sample_m": levels[k] - levels[k + 1]
                            if k is not None
                            else None,
                            "grade": grades[e],
                        }
                    )
                if focus == 910 and radius == 15:
                    trial = (levels[0] - levels[-1]) / net.loc[path, "length_m"].sum()
                    write(root, lines, profiles, "single", {focus: trial})
                    write(root, lines, profiles, "joined", grades)
            write(root, lines, profiles, f"all{radius}", connected)
    pd.DataFrame(results).to_csv(
        root / "anchors.csv", index=False, float_format="%.12g"
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
