"""Run the original WEPPcloud fixtures and three peak-flow reproducer decks."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from replay import ENV, RUST, execute


def simulate(case):
    root = work / "fixtures" / case.name
    shutil.copytree(
        case / "runs", root / "runs", ignore=shutil.ignore_patterns("*.err")
    )
    deck = root / "runs/p106.run"
    deck.write_bytes(deck.read_bytes().replace(b".pass.dat", b".hbp"))
    (root / "output").mkdir()
    with (root / "daily.csv").open("wb") as out:
        subprocess.run(
            [RUST, "run", "p106.run", "--output", "daily"],
            cwd=deck.parent,
            env=ENV,
            stdout=out,
            check=True,
        )
    if execute(root, work / "bin", 106):
        raise RuntimeError(case.name)
    print(case.name, "completed", flush=True)


if __name__ == "__main__":
    study, work = [Path(arg).resolve() for arg in sys.argv[1:]]
    cases = list((study / "fixtures/hill-106").glob("weppcloud-*"))
    cases += [
        p.parent
        for p in (
            study / "artifacts/openwepp-hill106-effective-duration-reproducer"
        ).glob("*/runs")
    ]
    assert len(cases) == 5
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(simulate, cases))
