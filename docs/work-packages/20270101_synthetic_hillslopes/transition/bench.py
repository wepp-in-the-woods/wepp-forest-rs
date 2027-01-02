"""Balanced timing blocks on two CPU sockets, with release output checks."""

import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

src, control, root = [Path(s).resolve() for s in sys.argv[1:4]]
candidate = sys.argv[4]
here = Path(__file__).resolve().parent.parent / "exchange"


def hashes(p):
    return {
        str(f.relative_to(p)): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in p.rglob("*")
        if f.is_file()
    }


assert hashes(src) == json.loads((here / "decks.json").read_text())
expected = {
    (int(r["hill"]), r["schedule"]): r["output_hash"]
    for r in csv.DictReader((here / "benchmark.csv").open())
}


def bench(pair):
    cpu, h = pair
    rows = []
    order = ["hour", "adaptive", candidate, "ten"]
    for index in range(16):
        mode = order[(index % 4 + index // 4) % 4]
        core = cpu + 12 * ((index // 4) % 2)
        binary = root / ("release-" + mode) if mode == candidate else control / mode
        p = root / "bench" / str(index) / str(h)
        shutil.copytree(src / str(h), p)
        with (p / "log").open("w") as log:
            subprocess.run(
                [
                    "/usr/bin/time",
                    "-o",
                    "time",
                    "-f",
                    "%e,%U,%S,%M",
                    "taskset",
                    "-c",
                    str(core),
                    binary,
                    "hillslopes",
                    "output",
                    "run.toml",
                    "--threads",
                    "1",
                ],
                cwd=p,
                stdout=log,
                stderr=log,
                check=True,
            )
        wall, user, system, rss = map(float, (p / "time").read_text().split(","))
        ledgers = re.findall(
            r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
            (p / "log").read_text(),
        )
        assert len(ledgers) == 5 and all(
            int(n) == 16802 and abs(float(m)) <= float(b) for _, n, _, m, b in ledgers
        )
        files = {"output/" + k: v for k, v in hashes(p / "output").items()}
        sig = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        target = (
            (root / mode / str(h) / "digest").read_text()
            if mode == candidate
            else expected[h, mode]
        )
        assert len(files) == 10 and sig == target, (p, sig, target)
        rows.append(
            {
                "hill": h,
                "core": core,
                "order": index + 1,
                "schedule": mode,
                "wall_s": wall,
                "cpu_s": round(user + system, 2),
                "max_mib": rss / 1024,
                "output_hash": sig,
            }
        )
        print(h, index, mode, wall, flush=True)
    return rows


with ThreadPoolExecutor(5) as pool:
    rows = [
        r
        for batch in pool.map(bench, enumerate([350, 547, 548, 549, 581]))
        for r in batch
    ]
with (root / "results/benchmark.csv").open("w") as f:
    writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
