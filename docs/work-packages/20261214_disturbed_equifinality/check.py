"""Verify a noncentral grid corner independently through complete release decks."""

import io
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

repo = Path(__file__).resolve().parents[3]
eq = Path(sys.argv[1]).resolve()
src = eq / "canonical/runs"


def verify(i):
    dest = eq / "check" / str(i)
    dest.mkdir(parents=True, exist_ok=True)
    for f in [*src.glob("*.txt"), *src.glob(f"p{i}.*")]:
        if f.suffix != ".sol" and not (dest / f.name).exists():
            (dest / f.name).symlink_to(f)
    p = f"p{i}.sol"
    text = (src / p).read_text().splitlines()
    idx = text.index("Any comments:") + 3
    head, *fields = text[idx].rsplit(None, 3)
    text[idx] = (
        head
        + " "
        + " ".join(
            str(float(x) * v) for x, v in zip(fields, (0.5, 2, 0.5), strict=True)
        )
    )
    (dest / p).write_text("\n".join(text) + "\n")
    raw = subprocess.check_output(
        [
            repo / "target/release/wepp-forest-rs",
            "run",
            f"p{i}.run",
            "--output",
            "daily",
        ],
        cwd=dest,
        env={k: v for k, v in os.environ.items() if not k.startswith("WEPP_")},
    )
    a = np.load(eq / f"april/{i}/result.npz")
    grid = a["grid"]
    full = np.loadtxt(io.BytesIO(raw), delimiter=",", skiprows=1, usecols=(4, 18, 17))
    assert np.array_equal(full[:, :2], a["rust"][:, :2])
    expected = np.zeros(len(full))
    expected[grid[:, 0].astype(int)] = grid[:, 3 + 20]
    assert np.array_equal(expected, full[:, 2]), (i, np.max(abs(full[:, 2] - expected)))
    return i


ids = pd.read_csv(eq / "cases.csv").query("id == representative").id
with ThreadPoolExecutor(12) as pool:
    for i in pool.map(verify, ids):
        print(i, flush=True)
