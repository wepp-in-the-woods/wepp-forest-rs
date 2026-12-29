"""Manual full-history contrasts outside the speed measurements."""

import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench import launch
from histories import roots, deck


def stage(old, folder, case):
    # Historical HBP routing, change only the channel restriction footer.
    path = folder / "free"
    shutil.copytree(
        old / "runs",
        path / "runs",
        ignore=lambda _, paths: [
            p
            for p in paths
            if p
            not in (
                "pw0.sol",
                "pw0.slp",
                "width.slp",
                "pw0.man",
                "pw0.chn",
                "pw0.str",
                "pw0.cli",
                "chan.inp",
                "pmetpara.txt",
                "gwcoeff.txt",
                "frost.txt",
                deck(case),
            )
        ],
    )
    (path / "output").symlink_to((old / "output").resolve())
    shutil.copyfile(folder / "runs/pw0.sol", path / "runs/pw0.sol")
    return path / "runs" / deck(case)


def run(args):
    case, name, control, binary, folder = args
    result = launch(binary, control, folder / name, "0-47")
    print(case, name, result, flush=True)


if __name__ == "__main__":
    a, b, root, baseline, candidate = map(Path, sys.argv[1:6])
    cases = []
    for case in sys.argv[6:]:
        folder = root / case
        old = roots(a, b)[case]
        assert (folder / "verified.csv").exists()
        cases.append((case, "footer", stage(old, folder, case), baseline, folder))
        for pct in [0, 50, 100]:
            path = "pw0.run.toml" if pct == 100 else f"local{pct}.toml"
            cases.append((case, f"f{pct}", folder / "runs" / path, candidate, folder))
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run, cases))
