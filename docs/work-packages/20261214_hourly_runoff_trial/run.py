"""Run identical complete slope histories and retain keyed numeric records."""

import io
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1]).resolve()
inputs = Path(sys.argv[2]).resolve()
src = inputs / "canonical/runs"
ids = pd.read_csv(inputs / "cases.csv").representative.unique()
trials = ["control", "aggregate", "timing", "hourly", "late", "direct"]
days = pd.date_range("2000", "2099-12-31")
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}


def replay(i):
    args = ["run", f"p{i}.run", "--output", "daily"]
    base = subprocess.check_output([root / "baseline", *args], cwd=src, env=env)
    folder = root / str(i)
    folder.mkdir(exist_ok=True)
    for trial in trials:
        result = subprocess.run(
            [root / "rust/target/release/wepp-forest-rs", *args],
            cwd=src,
            env=dict(env, PEAK_TRIAL=trial),
            capture_output=True,
            check=False,
        )
        if result.returncode:
            print(i, trial, result.stderr.decode()[-700:], flush=True)
            return False
        if trial == "control":
            assert base.splitlines() == [
                line.rsplit(b",", 13)[0] for line in result.stdout.splitlines()
            ]
        a = pd.read_csv(io.BytesIO(result.stdout), float_precision="round_trip")
        assert (a.ofe == 1).all() and np.array_equal(
            a.simulation_year, days.year - 1999
        )
        assert np.array_equal(a.julian_day, days.dayofyear)
        assert np.isfinite(a.to_numpy()).all()
        assert (
            a[["runoff_mm", "peak_mm_h", "sed_leave_kg_m", "direct_mm", "return_mm"]]
            .min()
            .min()
            >= 0
        )
        np.testing.assert_allclose(
            a.direct_mm + a.return_mm, a.runoff_mm, rtol=4 * np.finfo("f").eps
        )
        a.to_parquet(folder / f"{trial}.parquet", index=False)
    print(i, "ok", flush=True)
    return True


with ProcessPoolExecutor(12) as pool:
    passed = list(pool.map(replay, map(int, sys.argv[3:]) if sys.argv[3:] else ids))
assert all(passed), sum(passed)
