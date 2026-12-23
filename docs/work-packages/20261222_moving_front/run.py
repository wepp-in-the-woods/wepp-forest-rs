"""Manual bounded controls. Fresh working directories, deterministic output order."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def matrix():
    for n in (640, 320, 160, 80, 40, 20):
        for i in (1641, 925):
            for case in ["base", "exact"]:
                yield i, case, n
            if n in (40, 80, 160):
                for case in ["step", "shift"]:
                    yield i, case, n
        yield 1641, "water", n


def run(lab, out):
    def one(params):
        i, case, n = params
        d = lab / f"{i}-{case}-{n}"
        d.mkdir()
        shutil.copy(lab / "inputs.csv", d)
        subprocess.run(
            [lab / "target/release/waves", str(i), case, str(n)], cwd=d, check=True
        )
        print(d.name, flush=True)
        return d

    out.mkdir(exist_ok=True)
    with ThreadPoolExecutor(12) as pool:
        roots = list(pool.map(one, matrix()))
    cycles = [one((idx, "cycle", 32)) for idx in (1641, 925)]
    shutil.copy(cycles[0] / "geometry.csv", out)
    for name in ["events", "minerals", "sections", "water", "cycle", "fate"]:
        file = name + ".csv"
        with (out / file).open("w") as f:
            for i, root in enumerate(cycles if name in ["cycle", "fate"] else roots):
                with (root / file).open() as src:
                    header = next(src)
                    if i == 0:
                        f.write(header)
                    shutil.copyfileobj(src, f)


if __name__ == "__main__":
    run(*[Path(p).resolve() for p in sys.argv[1:]])
