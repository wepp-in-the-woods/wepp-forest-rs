"""Compare all frozen synthetic profiles. Run only the rectangular ones twice."""

import csv
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

pilot = Path(__file__).resolve().parent.parent / "i0"
sys.path.insert(0, str(pilot))
from cases import WIDTH, matrix
from pilot import launch, sha

root, exe, trial = [Path(s).resolve() for s in sys.argv[1:]]
workers = 6
launch(root, {"stock": exe}, workers)
assert (root / "manifest.json").read_bytes() == (pilot / "manifest.json").read_bytes()


def read(path):
    return {row.pop("case"): row for row in csv.DictReader(path.open())}


original = read(pilot / "hashes.csv")
outputs = read(root / "hashes.csv")
profiles = dict(matrix())
assert outputs.keys() == original.keys()


def check(case):
    profile, weather = case.rsplit("-", 1)
    opts = profiles[profile]
    widths = opts.get("widths", WIDTH["equal"])
    p = root / case
    ledgers = re.findall(
        r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
        (p / "stock.log").read_text(),
    )
    assert len(ledgers) == 5 and all(
        int(n) == 366 and abs(float(m)) <= float(b) for _, n, _, m, b in ledgers
    )
    if len(widths) == 1 or len(set(widths)) > 1:
        assert outputs[case] == original[case], case
        return "single" if len(widths) == 1 else "mapped"
    with (p / "reference.log").open("w") as log:
        subprocess.run(
            [trial, "hillslopes", "reference", "run.toml", "--threads", "1"],
            cwd=p,
            stdout=log,
            stderr=log,
            check=True,
        )
    assert outputs[case] == {
        str(f.relative_to(p / "reference")): sha(f.read_bytes())
        for f in (p / "reference").rglob("*")
        if f.is_file()
    }, case
    if opts.get("shared"):
        grade, _, cover = profile.split("-")
        assert outputs[case] == outputs[f"{grade}-equal-{cover * 3}-{weather}"]
        return "shared"
    return "rectangle"


with ThreadPoolExecutor(workers) as pool:
    print(Counter(pool.map(check, outputs)))
print("Changed since pilot", sum(outputs[k] != original[k] for k in outputs))
