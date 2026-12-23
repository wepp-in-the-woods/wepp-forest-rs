"""Route full histories with a fixed channel binary and the earlier side probe."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SIDE = Path(__file__).resolve().parent.parent / "20261222_side_inflows"
sys.path.insert(0, str(SIDE))
from run import BINARY, PAIR, products, route


def control(prior, root):
    # The clock fix changes HBP interval bytes. Compare the instrumented
    # control with fresh release passes and the earlier physical reports.
    for deck in PAIR:
        reports = root / "reference/hist" / str(deck) / "mesh-2/reports"
        src = prior / ("control/1143/output" if deck == 1143 else "side/1143/passes")
        shutil.copytree(root / "control" / str(deck), reports)
        assert products(src / "interchange") == products(reports / "interchange")
        assert products(reports) == products(root / "runs" / str(deck) / "1/reports")


def watershed(prior, root, d):
    original = prior / "side/1143"
    site = root / "net" / str(d) / "1143"
    site.mkdir(parents=True)
    for item in [*original.glob("w.*"), original / "ws.toml", original / "chan.inp"]:
        shutil.copy(item, site)
    shutil.copytree(original / "runs", site / "runs")
    (site / "passes").mkdir()
    for n, deck in enumerate(PAIR, 1):
        path = root / "runs" / str(deck) / str(d) / "reports" / f"H{n}.hbp"
        shutil.copy(path, site / "passes")
    with (site / "boundary.csv").open("wb") as stream:
        subprocess.run(
            [BINARY, "pass-boundary", site / "ws.toml"], check=True, stdout=stream
        )
    probe = prior / "src/target/release/wepp-forest-rs"
    with ThreadPoolExecutor(3) as pool:
        jobs = [
            pool.submit(route, site, binary, name, n)
            for binary, name, n in [
                (BINARY, "1", 1),
                (BINARY, "8", 8),
                (probe, "probe", 8),
            ]
        ]
        for job in jobs:
            job.result()
    assert products(site / "1") == products(site / "8") == products(site / "probe")
    if d == 1:
        assert (site / "boundary.csv").read_bytes() == (
            original / "boundary.csv"
        ).read_bytes()
    print("verified routing", d, flush=True)


if __name__ == "__main__":
    prior, root = (Path(x).resolve() for x in sys.argv[1:3])
    for d in map(int, sys.argv[3:] or [1, 2, 4]):
        if d == 1:
            control(prior, root)
        watershed(prior, root, d)
