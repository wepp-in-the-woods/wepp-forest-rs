"""Compare production builds against the pinned hourly, extended and mapped runs."""

import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

study = Path(__file__).resolve().parent.parent
decks, root = (Path(x).resolve() for x in sys.argv[1:])
trial = study.parent / "20261231_wbt_variable_width_mofe/stage4c/hourly/flow10"
expected = {
    ("rect", r["hill"], r["schedule"]): r["output_hash"]
    for r in csv.DictReader((study / "transition/benchmark.csv").open())
}
for row in csv.DictReader((trial / "parity.csv").open()):
    if row["run"] == "cost" and row["mode"] == "hold10":
        shape, hill = row["profile"].split("/")
        expected[shape, hill, "hold10"] = row["digest"]


def hashes(p):
    return {
        str(f.relative_to(p)): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in p.rglob("*")
        if f.is_file()
    }


assert hashes(decks / "rect") == json.loads((study / "exchange/decks.json").read_text())


def check(pair):
    cpu, h = pair
    rows = []
    for i, version in enumerate(
        ["baseline", "adopted", "adopted", "baseline", "adopted"]
    ):
        core = cpu + (12 if i in (2, 3) else 0)
        shape = "rect" if i < 4 else "g2"
        mode = (
            ("hour" if version == "baseline" else "carry")
            if shape == "rect"
            else "hold10"
        )
        p = root / "runs" / str(i) / h
        shutil.copytree(decks / shape / h, p)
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
                    root / version,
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
        ledgers = re.findall(
            r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
            (p / "log").read_text(),
        )
        assert len(ledgers) == 5 and all(
            int(n) == 16802 and abs(float(m)) <= float(b) for _, n, _, m, b in ledgers
        )
        files = {"output/" + k: v for k, v in hashes(p / "output").items()}
        sig = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        assert len(files) == 10 and sig == expected[shape, h, mode], (
            p,
            sig,
            expected[shape, h, mode],
        )
        wall, user, system, rss = map(float, (p / "time").read_text().split(","))
        rows.append(
            {
                "shape": shape,
                "hill": h,
                "build": version,
                "core": core,
                "order": i + 1,
                "wall_s": wall,
                "cpu_s": round(user + system, 2),
                "max_mib": rss / 1024,
                "reference": mode,
                "output_hash": sig,
            }
        )
        print(h, i, mode, wall, flush=True)
    return rows


with ThreadPoolExecutor(5) as pool:
    rows = [
        r
        for batch in pool.map(check, enumerate(["350", "547", "548", "549", "581"]))
        for r in batch
    ]
with (root / "benchmark.csv").open("w") as f:
    writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
