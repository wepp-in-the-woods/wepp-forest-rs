"""Compare the two uninstrumented release builds on archived rectangular decks."""

import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).resolve().parent
src, root = [Path(a).resolve() for a in sys.argv[1:]]
trial = here.parents[1] / "20261231_wbt_variable_width_mofe/stage4c/hourly/flow10"


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def hashes(p):
    return {str(f.relative_to(p)): digest(f) for f in p.rglob("*") if f.is_file()}


assert hashes(src) == json.loads((here / "decks.json").read_text())
parity = {
    (r["profile"], r["mode"]): r["digest"]
    for r in csv.DictReader((trial / "parity.csv").open())
    if r["run"] == "cost"
}


def bench(pair):
    cpu, hill = pair
    rows = []
    for index, mode in enumerate(
        [
            "hour",
            "adaptive",
            "adaptive",
            "hour",
            "adaptive",
            "hour",
            "hour",
            "adaptive",
            "ten",
            "ten",
            "ten",
            "ten",
        ]
    ):
        p = root / str(index) / str(hill)
        core = cpu + (12 if 4 <= index < 8 or index >= 10 else 0)
        if not (p / "time").exists():
            shutil.copytree(src / str(hill), p)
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
                        root / mode,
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
            int(n) == 16802 and abs(float(e)) <= float(b) for _, n, _, e, b in ledgers
        )
        files = {"output/" + name: v for name, v in hashes(p / "output").items()}
        assert all(
            (p / key).read_bytes() == (src / str(hill) / key).read_bytes()
            for key in hashes(src / str(hill))
        )
        assert len(files) == 10
        sig = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        same = (
            sig
            == parity[
                f"rect/{hill}",
                {"hour": "stock", "adaptive": "hold10", "ten": "ten"}[mode],
            ]
        )
        print(hill, index, mode, wall, same, flush=True)
        rows.append(
            {
                "hill": hill,
                "core": core,
                "order": index + 1,
                "schedule": mode,
                "wall_s": wall,
                "cpu_s": round(user + system, 2),
                "max_mib": rss / 1024,
                "output_hash": sig,
                "matched": same,
            }
        )
    return rows


with ThreadPoolExecutor(5) as pool:
    rows = [
        row
        for batch in pool.map(bench, enumerate([350, 547, 548, 549, 581]))
        for row in batch
    ]
with (root / "benchmark.csv").open("w") as f:
    writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
assert all(r["matched"] for r in rows)
