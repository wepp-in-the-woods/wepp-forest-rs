"""Cross the January 1 liquid profiles and separate averaging from inheritance."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from replay import case, run


def roots(w, g):
    with (case(w, g, "blackwood", 101) / "err").open() as stream:
        x = np.array(
            [
                np.fromstring(r[5:], sep=",")
                for r in stream
                if r.startswith("ROOT,1996,366,")
            ]
        )
    assert x.shape == ((26 if g == "flux" else 52), 54)
    assert np.array_equal(x[:, 2], np.arange(len(x)) + 1)
    assert np.ptp(x[:, 3]) == 0
    values = x[:, 12:].reshape(len(x), 6, 7)
    assert (values[:, :, 3] == 0).all()
    return values


def jobs(w):
    coarse, fine = roots(w, "flux"), roots(w, "half")
    assert np.array_equal(
        coarse[:, :, [0, 4, 5, 6]].repeat(2, axis=0), fine[:, :, [0, 4, 5, 6]]
    )
    c, f = coarse[:, :, 2], fine[:, :, 2]
    flat = f.reshape(26, 2, 6).mean(axis=1)
    for grid, opening, donor, limits in [
        ("flux", c, flat, coarse),
        ("half", f, c.repeat(2, axis=0), fine),
    ]:
        cases = {"self": opening, "cross": donor}
        if grid == "half":
            cases["flat"] = flat.repeat(2, axis=0)
        for k, band in [
            ("top", slice(0, 2)),
            ("mid", slice(2, 3)),
            ("deep", slice(3, None)),
        ]:
            a = opening.copy()
            a[:, band] = donor[:, band]
            cases[k] = a
        for name, stock in cases.items():
            assert np.all(stock >= 0) and np.all(
                stock <= limits[:, :, 6].astype("f").astype(float)
            )
            yield (
                w,
                grid + "_" + name,
                "blackwood",
                101,
                grid,
                8,
                0.5,
                np.stack([opening, stock], axis=-1),
            )


if __name__ == "__main__":
    with ThreadPoolExecutor(11) as pool:
        list(pool.map(lambda a: run(*a), list(jobs(Path(sys.argv[1]).resolve()))))
