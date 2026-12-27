"""Restore the fixed 80 m plane, including the split-cell reporting layout."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "20261226_hourly_snowpack/invariance"))
from expand import SIDECARS, digest, expand

PLANES = Path("/workdir/scratch/forest-spacing.q7giDE/final")


def layouts(w, b, m):
    out = w / "layouts" / b / m
    out.mkdir(parents=True)
    ref = None
    for k in (1, 2, 4, 10, 20, 40, "unequal"):
        src = PLANES / b / f"{m}-room-{4 if k == 'unequal' else k}"
        if k == "unequal":
            f = out / "alt"
            r = f / "runs"
            r.mkdir(parents=True)
            for name in SIDECARS:
                (f / name).symlink_to(src / name)
            for p in (src / "runs").iterdir():
                if p.suffix != ".slp":
                    (r / p.name).symlink_to(p)
            lines = (src / "runs/p1.slp").read_text().splitlines()
            lengths = [1.25, 18.75, 5.5, 54.5]
            lines[3::2] = [f"2 {x}" for x in lengths]
            (r / "p1.slp").write_text("\n".join(lines) + "\n")
            src = f
        else:
            lengths = [80 / k] * k
        target = out / str(k)
        shares = expand(src, target, 1)
        assert (
            np.array_equal(shares.sum(axis=1), lengths)
            and (shares.sum(axis=0) == 1).all()
        )
        np.save(out / f"{k}.npy", shares)
        key = digest(target)
        if ref is None:
            ref = key
        assert key == ref
    return out / "1/runs"


if __name__ == "__main__":
    sys.modules.pop("panel", None)
    from run import launch

    w = Path(sys.argv[1]).resolve()
    jobs = [
        (w, "localplane", b, 1, m, layouts(w, b, m))
        for b in ["blackwood", "cedar"]
        for m in "DS"
    ]
    with ThreadPoolExecutor(4) as pool:
        codes = list(pool.map(lambda t: launch(*t), jobs))
        if any(codes):
            raise RuntimeError(codes)
