"""Run complete histories in isolated directories. Concurrent arms use equal worker counts."""

import concurrent.futures as cf
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
from stage import deck, sha


def run(root, arms, workers):
    solver = root / "solver"
    digest = sha(solver)
    table = pd.read_csv(root / "results/cases.csv")

    def job(r):
        a, i = r.arm, r.hill
        path = root / a / str(i)
        dest = path / "pass.hbp"
        src = root / "inputs" / deck(a)
        assert (
            sha(path / "fractions") == r.fraction_sha
            and sha(src / f"p{i}.sol") == r.soil_sha
        )
        with dest.open("xb") as out, (path / "log").open("x") as log:
            rc = subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "cost,%e,%U,%S,%M",
                    solver,
                    "write-pass",
                    src / f"p{i}.run.toml",
                ],
                cwd=path,
                stdout=out,
                stderr=log,
                check=False,
            ).returncode
        if rc == 0:
            (path / "ok").write_text(digest)
        print(a, i, rc, flush=True)
        return rc

    def batch(group):
        cases = table[
            (table.arm == table.source) & table.arm.isin(group.split(","))
        ].copy()
        cases["weight"] = cases.length * cases.ofes
        start = time.monotonic()
        with cf.ThreadPoolExecutor(max_workers=workers) as pool:
            errors = sum(
                pool.map(job, cases.sort_values("weight", ascending=False).itertuples())
            )
        (root / f"{group}.elapsed").write_text(f"{time.monotonic() - start:.3f}\n")
        return errors

    with cf.ThreadPoolExecutor(max_workers=len(arms)) as pool:
        assert not sum(pool.map(batch, arms))


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), sys.argv[3:], int(sys.argv[2]))
