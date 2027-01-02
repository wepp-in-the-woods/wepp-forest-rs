"""Rebuild the I1 subset from pinned I0 inputs and audit the production trace."""

import csv
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

base = Path(__file__).resolve().parent.parent / "i0"
sys.path.insert(0, str(base))
from cases import GRADES, WIDTH, deck, matrix, weather, write
from pilot import manifest, sha


def jobs():
    for g in GRADES:
        for w in [*WIDTH, "single"]:
            for c in "FB":
                for k in range(1, 7):
                    yield g, w, c, f"C{k}"


def key(g, w, c, k):
    return f"{g}-{w}-{c if w == 'single' else c * 3}-{k}"


if __name__ == "__main__":
    spec = json.loads((base / "manifest.json").read_text())
    profiles = dict(matrix())
    reference = {r.pop("case"): r for r in csv.DictReader((base / "hashes.csv").open())}
    top = Path(sys.argv[1]).resolve()
    mode = sys.argv[2]
    assert mode in ("trace", "fixed")

    def run(args):
        id = key(*args)
        name, k = id.rsplit("-", 1)
        p = top / "cases" / mode / id
        inputs = deck(**profiles[name])
        assert manifest(inputs) == spec["profiles"][name]
        inputs["p.cli"] = weather(k)
        assert sha(inputs["p.cli"].encode()) == spec["weather"][k]
        write(p, inputs)
        with (p / "log").open("w") as f:
            r = subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "%e %U %S %M",
                    "-o",
                    "time",
                    top / mode,
                    "hillslopes",
                    "out",
                    "run.toml",
                    "--threads",
                    "1",
                ],
                cwd=p,
                stdout=f,
                stderr=f,
                check=False,
            )
        if r.returncode:
            print(id, (p / "log").read_text()[-250:], flush=True)
            return False
        if mode == "trace":
            assert {
                str(f.relative_to(p / "out")): sha(f.read_bytes())
                for f in (p / "out").rglob("*")
                if f.is_file()
            } == reference[id], id
        return True

    with ThreadPoolExecutor(8) as pool:
        done = list(pool.map(run, jobs()))
    print(mode, sum(done), len(done))
    assert all(done)
