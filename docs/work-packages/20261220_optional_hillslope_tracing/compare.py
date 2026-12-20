"""Run archived TOML with main, the channel-writer control and default candidate on Forest."""
import argparse
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("deck", type=Path)
parser.add_argument("dest", type=Path)
parser.add_argument("main", type=Path)
parser.add_argument("writer", type=Path)
parser.add_argument("candidate", type=Path)
parser.add_argument("--rotation", choices=range(3), type=int, default=0)
args = parser.parse_args()
cores = ["0-3,12-15", "4-7,16-19", "8-11,20-23"]


def replay(item):
    i, name = item
    dest = args.dest / f"{name}-{args.rotation}"
    dest.mkdir(parents=True)
    cpus = cores[(i + args.rotation) % len(cores)]
    with (dest / "stderr").open("w") as log:
        subprocess.run(["/usr/bin/time", "-f", "%e,%U,%S,%M", "-o", dest / "time.csv",
                        "taskset", "-c", cpus, getattr(args, name).resolve(), "watershed",
                        args.deck.resolve(), dest / "output", "--threads", "8",
                        "--pass-memory-mib", "1024"], check=True, stderr=log)


with ThreadPoolExecutor(3) as pool:
    list(pool.map(replay, enumerate(["main", "writer", "candidate"])))
