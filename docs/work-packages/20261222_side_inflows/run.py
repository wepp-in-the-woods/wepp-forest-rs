"""Run the same corrected passes at the heads and on opposite banks."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261222_confluence"))
from replay import BINARY, prepare, products, route

PAIR = (1143, 925)
CASES = ("head", "side", "mirror")


def regenerate(prior, root, deck):
    old = prior / "control" / str(deck)
    new = root / "control" / str(deck)
    runs = shutil.copytree(old / "runs", new / "runs")
    shutil.copy(old / "pw0.run.toml", new)
    with (new / "hill.log").open("wb") as log:
        subprocess.run(
            [
                BINARY,
                "hillslopes",
                new / "output",
                runs / "hill.toml",
                "--threads",
                "1",
            ],
            stderr=log,
            check=True,
        )


def run(prior, root):
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda d: regenerate(prior, root, d), PAIR))
        # Reuse the three-reach geometry and the H2 pass body check.
        prepare(PAIR, root, root / "head")
        head = root / "head" / "1143"
        with (head / "ws.toml").open("a") as stream:
            stream.write("\n[routing]\ntrace_hillslope_sediment = true\n")
        for case in CASES:
            site = root / case / "1143"
            if case != "head":
                shutil.copytree(
                    head, site, ignore=shutil.ignore_patterns("1", "8", "*.log")
                )
                lines = (head / "w.str").read_text().splitlines()
                for hill, slot in enumerate((1, 2) if case == "side" else (2, 1), 1):
                    fields = lines[hill].split()
                    assert fields[1:4] == ["0", "0", str(hill)]
                    fields[slot], fields[3] = fields[3], "0"
                    lines[hill] = " ".join(fields)
                (site / "w.str").write_text("\n".join(lines) + "\n")
                with (site / "boundary.csv").open("wb") as stream:
                    subprocess.run(
                        [BINARY, "pass-boundary", site / "ws.toml"],
                        check=True,
                        stdout=stream,
                    )
                assert (site / "boundary.csv").read_bytes() == (
                    head / "boundary.csv"
                ).read_bytes()
                assert products(site / "passes") == products(head / "passes")
            list(pool.map(lambda n, site=site: route(site, BINARY, str(n), n), (1, 8)))
            assert products(site / "1") == products(site / "8")
        assert products(root / "side/1143/1") == products(root / "mirror/1143/1")


if __name__ == "__main__":
    prior, root = (Path(x).resolve() for x in sys.argv[1:])
    (root / "head").mkdir()
    run(prior, root)
