"""Independent layer-by-layer regrouping for distributed plane diagnostic windows."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "d6"))
from layers import reduce_one
from reduce import HERE, save, trial


def check(w, b):
    p = trial(w, "localplane", b, 1, "D")
    assert (p / "exit").read_text().strip() == "0"
    _, meta = reduce_one(p)
    x = pd.read_parquet(p / "layers.parquet")
    assert x.area.eq(160).all()
    for term in ["closing", "ice", "root", "lateral", "basal"]:
        a = x.pivot(
            index=["date", "hour", "bottom"], columns="cell", values=term
        ).to_numpy()
        assert a.shape[1] == 80 and np.isfinite(a).all()
        for k in [1, 2, 4, 10, 20, 40, "unequal"]:
            shares = np.load(w / "layouts" / b / "D" / f"{k}.npy")
            grouped = np.einsum("ij,kj->ik", a, shares).sum(axis=1) / 80
            gap = abs(grouped - a.mean(axis=1))
            assert (gap <= 80 * np.finfo(float).eps * np.abs(a).mean(axis=1)).all()
            yield {**meta, "field": term, "layout": k, "error_mm": gap.max()}


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    save(
        pd.DataFrame(r for b in ["blackwood", "cedar"] for r in check(w, b)),
        HERE / "storage.csv",
    )
