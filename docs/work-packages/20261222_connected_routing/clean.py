"""Repeat without probes and compare every product, including chemistry."""

import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from replay import CASES_TO_RUN, run


def products(dest):
    paths = [*dest.glob("output/**/*"), dest / "budget.csv"]
    return {
        p.relative_to(dest): hashlib.sha256(p.read_bytes()).digest()
        for p in paths
        if p.is_file()
    }


if __name__ == "__main__":
    root, binary = (Path(x).resolve() for x in sys.argv[1:])
    clean = root / "control"
    clean.mkdir()
    print("clean", hashlib.sha256(binary.read_bytes()).hexdigest(), flush=True)

    def check(idx):
        run(clean, binary, idx)
        dest = clean / str(idx)
        with (dest / "boundary.csv").open("xb") as output:
            subprocess.run(
                [binary, "pass-boundary", dest / "pw0.run.toml"],
                stdout=output,
                check=True,
            )
        expected = products(dest)
        found = products(root / str(idx))
        assert expected and found == expected, (
            idx,
            [
                str(k)
                for k in expected.keys() | found.keys()
                if expected.get(k) != found.get(k)
            ],
        )
        print(idx, len(expected), "matched", flush=True)

    with ThreadPoolExecutor(7) as pool:
        list(pool.map(check, CASES_TO_RUN))
