"""Observe both the original and fixed-capacity histories in a scratch build."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

FIELDS = [
    "year",
    "day",
    "request",
    "residue",
    "start",
    "end",
    "rain",
    "ep",
    "es",
    "deep",
    "lateral",
    "fin",
    "storm",
    "ret",
    "q",
    "early",
    "last",
    "storm_peak",
    "before",
    "after",
    "ks",
    "suction",
    "plant",
    "cover",
]
DATES = np.arange("1980-01-01", "2025-01-01", dtype="datetime64[D]")
YEARS = DATES.astype("datetime64[Y]")
CASES = ["baseline", "cover-minus", "cover-plus"]


def read(path):
    data = np.fromfile(path, "<f8").reshape(len(DATES), len(FIELDS))
    assert np.array_equal(data[:, 0], YEARS.astype(int) + 1970)
    assert np.array_equal(data[:, 1], (DATES - YEARS).astype(int) + 1)
    assert np.isfinite(data).all()
    return data


def run(hill):
    out = work / "runs" / hill.parent.name / hill.name
    out.mkdir(parents=True, exist_ok=True)
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("WEPP_") and k != "CAPACITY"
    }
    cap = out / "control.bin"
    for case in CASES:
        src = hill / case
        for fixed in [False, True] if case != "baseline" else [False]:
            name = ("fixed-" if fixed else "") + case
            dest = out / (name + ".bin")
            opts = dict(env, OBSERVE=str(dest))
            if fixed:
                opts["CAPACITY"] = str(cap)
            result = subprocess.run(
                [
                    work / "target/release/wepp-forest-rs",
                    "run",
                    f"p{hill.name[1:]}.run",
                    "--output",
                    "daily",
                ],
                cwd=src / "runs",
                env=opts,
                check=False,
                capture_output=True,
            )
            if result.returncode:
                raise RuntimeError((src, result.stderr[-700:]))
            assert result.stdout.count(b"\n") == len(DATES) + 1
            if not fixed:
                if plain:
                    expected = subprocess.check_output(
                        [plain, "run", f"p{hill.name[1:]}.run", "--output", "daily"],
                        cwd=src / "runs",
                        env=env,
                    )
                    assert result.stdout == expected, src
                else:
                    assert (src / "rust.csv").read_bytes() == result.stderr, src
            (out / (name + ".csv")).write_bytes(result.stderr)
            data = read(dest)
            if case == "baseline":
                data[:, FIELDS.index("request")].astype("<f4").tofile(cap)


if __name__ == "__main__":
    work, census = map(Path, sys.argv[1:3])
    plain = Path(sys.argv[4]) if len(sys.argv) > 4 else None
    hills = sorted(p.parent for p in (census / "cases").glob("*/*/cover-plus"))
    assert len(hills) == 264
    with ThreadPoolExecutor(int(sys.argv[3])) as pool:
        for i, _ in enumerate(pool.map(run, hills), 1):
            if i % 20 == 0:
                print(i, flush=True)
