"""Reconstruct every December closing layer from the independent ROOT path."""

import sys
from pathlib import Path

import numpy as np
from instrument import BASE, sha

sys.path.insert(0, str(BASE / "d5"))
from swap import COUNTS, opening

root = Path(sys.argv[1]) / "recheck"
archive = root / "0.5-8/blackwood"
stocks = {n: opening(archive, n) for n in COUNTS}
for n in COUNTS:
    for src, y in stocks.items():
        path = root / "mapped" / f"{n}-{src}"
        prior, new = np.loadtxt(path / "stocks").reshape(n, 6, 2).transpose(2, 0, 1)
        assert np.array_equal(prior, stocks[n])
        expected = np.repeat(y, max(1, n // src), axis=0).reshape(n, -1, 6).mean(1)
        assert np.array_equal(new, expected)
        np.testing.assert_allclose(
            new.mean(0), y.mean(0), rtol=4 * n * np.finfo(float).eps, atol=0
        )
        if n == src:
            hbp = "hills/1/H1.hbp"
            assert sha(path / hbp) == sha(archive / f"D-room-{n}" / hbp)
        print(n, src, sha(path / "stocks"), sha(path / "hills/1/H1.hbp"))
