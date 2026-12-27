"""Check reporting overlap without remeshing the winter experiments."""

import sys
from fractions import Fraction as F
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from pin import GROUP, HERE, path

# isort: split
from geometry import split
from interface import verify
from panel import ARCHIVE, digest
from results import save


def shares(edges, groups):
    bins = [F(i, groups) for i in range(groups + 1)]
    weights = [
        [max(0, min(b, d) - max(a, c)) / (d - c) for c, d in pairwise(edges)]
        for a, b in pairwise(bins)
    ]
    assert all(sum(column) == 1 for column in zip(*weights, strict=True))
    assert all(
        sum(w * (d - c) for w, (c, d) in zip(row, pairwise(edges), strict=True))
        == F(1, groups)
        for row in weights
    )
    return np.array(weights, float)


def check_field(r):
    b, h, n = r.basin, r.hill, r.groups
    src = ARCHIVE / b / "D-room/runs"
    slp = (src / f"p{h}.slp").read_text().splitlines()
    assert int(slp[1]) == 1
    count = len(list(split(F(slp[3].split()[1]), slp[4])))
    assert count == r.cells
    assert digest(GROUP / f"terrain/{b}/{h}/{n}/mapped/p{h}.slp") == r.slope_sha
    # The 1 m grid stays on the original slope. Only the reporting weights vary.
    w = shares([F(i, count) for i in range(count + 1)], n)
    p = path(GROUP, "local", b, h, "S") / "hills" / str(h) / "interchange/H.wat.parquet"
    x = pd.read_parquet(p, columns=["OFE", "Area", "Ep", "Es", "Er", "SoilWaterTotal"])
    assert np.array_equal(
        x.OFE.to_numpy().reshape(-1, count)[0], np.arange(1, count + 1)
    )
    area = x.Area.to_numpy(float).reshape(-1, count)
    assert (area == area[0, 0]).all()

    def check(depth):
        volumes = depth.to_numpy(float).reshape(-1, count) * area / 1000
        reference = volumes.sum(axis=1)
        reported = np.einsum("ij,kj->ik", volumes, w).sum(axis=1)
        error = abs(reported - reference)
        assert (error <= (count + n + 2) * np.finfo(float).eps * abs(reference)).all()
        return error.max()

    return {
        "basin": b,
        "hill": h,
        "groups": n,
        "phys_cells": count,
        "remeshed": r.mapped,
        "split_cells": ((w > 0).sum(axis=0) > 1).sum(),
        "worst_et_m3": check(x.Ep.astype(float) + x.Es + x.Er),
        "worst_stock_m3": check(x.SoilWaterTotal),
    }


def main(w):
    rows = [
        check_field(r)
        for r in pd.read_csv(HERE.parent / "d6_group/terrain.csv").itertuples()
    ]
    assert len(rows) == 18
    save(pd.DataFrame(rows), w / "mapping.csv")
    # Cross real file identities on a synthetic strip. Place the management
    # contact inside a physical column and the soil contact at its midpoint face.
    src = ARCHIVE / "blackwood/D-room/runs"
    records = []
    for ext, fraction in [("man", F(1, 3)), ("sol", F(1, 2))]:
        tags = [digest(src / f"p{h}.{ext}") for h in [101, 161]]
        assert len(set(tags)) == 2
        for order in [tags, tags[::-1]]:
            edges = sorted({F(i, 26) for i in range(27)} | {fraction})
            for n in [2, 4, 5, 10]:
                weights = shares(edges, n)
                for k, (left, right) in enumerate(pairwise([F(0), fraction, F(1)])):
                    cols = [
                        j
                        for j, (a, b) in enumerate(pairwise(edges))
                        if left <= a < b <= right
                    ]
                    amount = sum(
                        (b - a) for j, (a, b) in enumerate(pairwise(edges)) if j in cols
                    )
                    assert amount == right - left
                    records.append(
                        {
                            "property": ext,
                            "groups": n,
                            "start": str(left),
                            "stop": str(right),
                            "sha256": order[k],
                            "fragments": len(cols),
                            "reports": int((weights[:, cols].sum(axis=1) > 0).sum()),
                        }
                    )
    save(pd.DataFrame(records), w / "contacts.csv")
    # The D6 verifier writes layers.parquet. Keep that output in scratch.
    replay = w / "interfaces"
    pairs = []
    for kind in ["shallow", "deepen"]:
        for mode in "SD":
            g = kind if mode == "D" else "local" + kind
            p = path(replay, g, "blackwood", 101, mode)
            p.mkdir(parents=True)
            for file in ["err", "hills"]:
                (p / file).symlink_to(path(GROUP, g, "blackwood", 101, mode) / file)
            pairs.append(verify(replay, kind, mode))
    save(pd.DataFrame(pairs), replay / "interface.csv")
    assert digest(replay / "interface.csv") == digest(
        HERE.parent / "d6_group/interface.csv"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
