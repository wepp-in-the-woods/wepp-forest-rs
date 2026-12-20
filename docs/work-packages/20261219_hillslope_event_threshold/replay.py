"""Replay three thresholds on Forest using disjoint eight-core CPU sets."""
import argparse
import subprocess
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("binary", type=Path)
parser.add_argument("archive", type=Path, help="extensional-deepness wepp/runs/pw0.run.toml")
parser.add_argument("scratch", type=Path, help="fresh trial directory on local storage")
args = parser.parse_args()
deck = args.archive.resolve()
root = args.scratch.resolve()
runs = root / "runs"
runs.mkdir(parents=True)
text = deck.read_text()
inputs = tomllib.loads(text)
assert "routing" not in inputs
(root / "output").symlink_to(deck.parent.parent / "output", target_is_directory=True)
for name in inputs["inputs"].values():
    if isinstance(name, str):
        (runs / name).symlink_to(deck.parent / name)


def replay(pair):
    cutoff, cores = pair
    trial = root / f"result-{cutoff}"
    trial.mkdir()
    config = runs / f"{cutoff}.toml"
    config.write_text(f"{text}\n[routing]\nhillslope_event_threshold_kg = {cutoff}\n")
    with (trial / "stderr").open("w") as log:
        subprocess.run(
            ["/usr/bin/time", "-f", "%e,%U,%S,%M", "-o", trial / "time.csv",
             "taskset", "-c", cores, args.binary.resolve(), "watershed", config,
             trial / "output", "--threads", "8", "--pass-memory-mib", "1024"],
            stderr=log, check=True,
        )


with ThreadPoolExecutor(3) as pool:
    list(pool.map(replay, [(0, "0-3,12-15"), (10, "4-7,16-19"), (100, "8-11,20-23")]))
