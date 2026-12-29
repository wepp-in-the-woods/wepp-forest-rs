"""Track first intake of each release. Compare one-hour exchanges with fixed openings."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from reduce import cell, extract, hour, targets
from run import put, sha
from tagged import TARGETS

kinds = ["rock", "cut", "pore"]


def study(path, i, arm):
    log = (path / "log").read_text().splitlines()
    ix = ["year", "doy", "h", "ofe"]
    g = extract(log, "hour", hour).sort_values(ix)
    c = extract(log, "cell", cell)
    tags = extract(log, "dye", hour[:4] + list(range(12))).sort_values(ix)
    fork = extract(log, "fork", ["x", "diverted", "deep", "side", "end"])
    w = pd.read_csv(path.parent.parent.parent / "experiment/results/cases.csv")
    n = w.loc[w.hill.eq(i), "ofes"].iloc[0]
    a = np.fromfile(path / "water", "<f8", count=n * 26).reshape(n, 26)
    out = []
    splits = []
    for z, (ev, year) in enumerate(zip(targets.date, [1994, 1999])):
        v = g[g.year == year]
        minted = v[kinds].to_numpy().reshape(168, n, 3) * a[:, 0, None]
        incoming, entry, wave, film = (
            tags[tags.year == year][list(range(12))]
            .to_numpy()
            .reshape(336, n, 4, 3)
            .transpose(2, 0, 1, 3)
        )
        assert min(entry.min(), incoming.min(), wave.min(), film.min()) >= -1e-10
        gross = minted.sum(0)
        for end in (168, 336):
            dep = gross + wave[:end].sum(0)
            pending = dep[:-1] - incoming[:end].sum(0)[1:]
            storage = film[end - 1]
            infiltrated = entry[:end].sum(0)
            err = incoming[:end].sum(0) + gross - dep - storage - infiltrated
            np.testing.assert_allclose(err, 0, atol=1e-8)
            assert pending.min() > -1e-8, (path, pending.min())
            for j, k in enumerate(kinds):
                out.append(
                    {
                        "hill": i,
                        "arm": arm,
                        "event": ev,
                        "day": end // 24,
                        "origin": k,
                        "issued": gross[:, j].sum(),
                        "terminal_local": gross[-1, j],
                        "arrived": dep[-1, j],
                        "taken": infiltrated[:, j].sum(),
                        "retained": storage[:, j].sum(),
                        "queued": pending[:, j].sum(),
                        "max_ofe_error": abs(err[:, j]).max(),
                    }
                )
        for x, part in fork.groupby("x"):
            j = int(x)
            mask = v.ofe.eq(j + 1)
            aa = a[j, 0]
            p = part.iloc[z * 168 : (z + 1) * 168]
            stock = (
                c[(c.year == year) & (c.ofe == j + 1)]
                .groupby(["doy", "h"])
                .end.sum()
                .values
                * aa
                * a[j, 1]
            )
            delta = stock - p.end.values
            full = v[mask][["incoming", "deep", "side"]].to_numpy() * aa
            np.testing.assert_allclose(p.diverted, full[:, 0], atol=1e-9)
            res = (
                full[:, 0]
                - delta
                - full[:, 1]
                + p.deep.values
                - full[:, 2]
                + p.side.values
            )
            np.testing.assert_allclose(res, 0, atol=1e-9)
            splits.append(
                {
                    "hill": i,
                    "ofe": j + 1,
                    "event": ev,
                    "arrival": p.diverted.sum(),
                    "full_stock": stock.sum(),
                    "local_stock": p.end.sum(),
                    "delta_stock": delta.sum(),
                    "full_deep": full[:, 1].sum(),
                    "local_deep": p.deep.sum(),
                    "full_side": full[:, 2].sum(),
                    "local_side": p.side.sum(),
                    "max_error": abs(res).max(),
                }
            )
    return out, splits


def run(root, results):
    out = []
    splits = []
    for i in TARGETS:
        for arm in ["C", "D0", "D1"]:
            if arm == "C" and i == 396:
                continue
            p = root / "traces" / arm / str(i)
            r = root / "experiment" / arm / str(i)
            for name in ("pass.hbp", "water", "terminal"):
                assert sha(p / name) == sha(r / name), (p, name)
            rows, tests = study(p, i, arm)
            out.extend(rows)
            splits.extend(tests)
    assert len(splits) == 10 and len(out) == 132
    put(pd.DataFrame(out), results / "pulses.csv")
    put(pd.DataFrame(splits), results / "forks.csv")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
