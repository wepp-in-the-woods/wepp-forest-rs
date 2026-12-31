"""Copy the fixed R4 evidence set. Compress the larger tables without changing numeric text."""

import gzip
import hashlib
import sys
from pathlib import Path


def publish(source, dest):
    dest.mkdir(parents=True, exist_ok=True)
    names = [
        "activity",
        "annual",
        "assignments",
        "audit",
        "cases",
        "cohorts",
        "cost",
        "daily.csv.gz",
        "differences",
        "episodes",
        "flood_scores",
        "floods",
        "flow",
        "handoff",
        "hill_cost",
        "hill_totals",
        "inputs.sha256",
        "liquid",
        "limbs",
        "paired_events",
        "local.csv.gz",
        "low_weeks",
        "monthly",
        "network_cost",
        "pairs",
        "receipts",
        "regroup",
        "router.sha256",
        "sediment",
        "total",
        "wet",
    ]
    hashes = []
    for n in sorted(names):
        name = n if "." in n else n + ".csv"
        data = (source / name).read_bytes()
        if n in ("monthly", "hill_totals", "handoff", "liquid"):
            name += ".gz"
            data = gzip.compress(data, mtime=0)
        (dest / name).write_bytes(data)
        hashes.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
    (dest / "outputs.sha256").write_text("".join(hashes))


if __name__ == "__main__":
    publish(Path(sys.argv[1]), Path(sys.argv[2]))
