"""Run the instrumented executable from the first day through the end of May 19."""

import argparse
import csv
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def run(job):
    mode, hill = job
    log = a.work / "trace" / mode / f"{hill}.log"
    deck = a.control / "full" / mode / f"runs/p{hill}.run.toml"
    if log.is_file() and log.read_bytes().splitlines()[-1:] == [
        f"END,{sizes[hill]}".encode()
    ]:
        return
    with log.open("wb") as f:
        result = subprocess.run(
            [a.work / "trace/full/model", "run", deck],
            stderr=f,
            stdout=subprocess.DEVNULL,
            check=False,
        )
    if result.returncode or log.read_bytes().splitlines()[-1:] != [
        f"END,{sizes[hill]}".encode()
    ]:
        print("failed", mode, hill, result.returncode, flush=True)
        raise RuntimeError(log)
    print(mode, hill, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("control", type=Path)
    ap.add_argument("--workers", type=int, default=20)
    a = ap.parse_args()
    with (Path(__file__).resolve().parents[1] / "spring/hills.csv").open() as f:
        sizes = {int(r["hill"]): int(r["ofes"]) for r in csv.DictReader(f)}
    queue = []
    for name in ["standard", "distributed"]:
        (a.work / "trace" / name).mkdir(exist_ok=True)
        with (a.control / "full" / name / "passes.csv").open() as f:
            order = sorted(
                csv.DictReader(f), key=lambda r: float(r["seconds"]), reverse=True
            )
        queue.extend((name, int(r["hill"])) for r in order)
    with ThreadPoolExecutor(a.workers) as pool:
        list(pool.map(run, queue))
