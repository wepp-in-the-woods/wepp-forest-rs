"""Run the selected-hour interventions and the full-history policies."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).resolve().parent
archive, root = [Path(s).resolve() for s in sys.argv[1:3]]
decks = archive / "decks/rect"
targets = {350: (11255, 4), 581: (6002, 16)}
hills = [350, 547, 548, 549, 581]


def hashes(p):
    return {
        str(f.relative_to(p)): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in p.rglob("*")
        if f.is_file()
    }


assert hashes(decks) == json.loads((here.parent / "exchange/decks.json").read_text())


def run(pair):
    core, (name, h) = pair
    p = root / name / str(h)
    shutil.copytree(decks / str(h), p)
    d, t = targets.get(h, (0, 0))
    (p / "experiment").write_text(f"{name} {d} {t}")
    with (p / "log").open("w") as log:
        subprocess.run(
            [
                "taskset",
                "-c",
                str(6 + core % 5),
                root / "research",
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
    assert len(files) == 10
    if name == "adaptive":
        assert (
            files
            == json.loads(
                (archive / f"cache/trials/hold10/rect/{h}/checks.json").read_text()
            )["files"]
        )
    (p / "digest").write_text(
        hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    )
    print(name, h, flush=True)


jobs = [
    (k, h)
    for k in (
        sys.argv[3:]
        or [
            "adaptive",
            "steps",
            "force",
            "freeze",
            "room",
            "flow",
            "carry",
            "space",
            "rain",
            "entry",
            "extra",
        ]
    )
    for h in (targets if k in ["steps", "force", "freeze"] else hills)
]
with ThreadPoolExecutor(5) as pool:
    list(pool.map(run, enumerate(jobs)))
