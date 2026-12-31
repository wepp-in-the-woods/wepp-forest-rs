"""Uninterrupted D6 experiments. One thread per deck in a private directory."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d6"))
from geometry import expand

CASES = [
    ("blackwood", 61),
    ("blackwood", 561),
    ("blackwood", 161),
    ("blackwood", 101),
    ("cedar", 381),
    ("cedar", 681),
]


def variants(b, h):
    yield "equal", 8
    yield "flux", 8
    if h == 61:
        return
    yield "clock", 16
    yield "half", 8
    yield "halfequal", 8
    yield "halfclock", 16
    if b == "cedar":
        yield "repeat", 8
        yield "redundant", 8
        yield "quarter", 16
        yield "strip", 16
        yield "halfstrip", 16


def stage(w, b, h, group):
    deck = w / "decks" / b / str(h) / "D"
    if group not in (
        "half",
        "halfclock",
        "quarter",
        "redundant",
        "halfstrip",
        "halfequal",
    ):
        return deck
    path = w / group / b / str(h) / "inputs"
    path.mkdir(parents=True)
    for file in deck.iterdir():
        if file.suffix not in [".man", ".sol", ".slp"]:
            (path / file.name).symlink_to(file)
    if group == "redundant":
        for suffix in ["man", "sol"]:
            (path / f"p{h}.{suffix}").symlink_to(deck / f"p{h}.{suffix}")
        slope = (deck / f"p{h}.slp").read_text().splitlines()
        for j in range(4, len(slope), 2):
            count, length = slope[j - 1].split()
            a = list(map(Fraction, slope[j].replace(",", " ").split()))
            x = (a[0] + a[2]) / 2
            y = (a[1] + a[3]) / 2
            slope[j - 1] = f"{int(count) + 1} {length}"
            pieces = slope[j].split()
            slope[j] = " ".join(
                [*pieces[:2], f"{float(x):.17g},", f"{float(y):.17g}", *pieces[2:]]
            )
        (path / f"p{h}.slp").write_text("\n".join(slope) + "\n")
    else:
        # Split every mapped soil cell equally so each original knot survives.
        factor = 4 if group == "quarter" else 2
        rows = expand(deck, path, h, Fraction(1, factor))
        assert len(rows) == factor * int(
            (deck / f"p{h}.slp").read_text().splitlines()[1]
        )
    return path


def start(w, b, h, group, steps):
    base = w / group / b / str(h) / "D" / "candidate"
    base.mkdir(parents=True)
    (base / "runs").symlink_to(stage(w, b, h, group))
    target = (
        0.25
        if group in ("strip", "halfstrip") or (group == "quarter" and h != 381)
        else 0.5
    )
    for key, value in {
        "trial": "room",
        "inflow": "same",
        "study-arm": "partial",
        "sync": f"{target} {steps} integrated",
    }.items():
        (base / key).write_text(value + "\n")
    if group not in ("equal", "halfequal"):
        (base / "discharge").touch()
    if group in ["equal", "flux"] and h != 61:
        (base / "layers").touch()
    binary = w / "candidate/model/target/release/wepp-forest-rs"
    cmd = [
        "/usr/bin/time",
        "-f",
        "cost %e %U %S %M",
        binary,
        "hillslopes",
        base / "hills" / str(h),
        base / "runs" / f"p{h}.run.toml",
        "--threads",
        "1",
    ]
    with (base / "err").open("xb") as f:
        rc = subprocess.run(
            cmd, check=False, cwd=base, stderr=f, stdout=subprocess.DEVNULL
        ).returncode
    (base / "exit").write_text(str(rc) + "\n")
    print(b, h, group, rc, flush=True)
    if h != 61:
        assert rc == 0


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    jobs = [(work, b, h, g, n) for b, h in CASES for g, n in variants(b, h)]
    with ThreadPoolExecutor(24) as pool:
        list(pool.map(lambda args: start(*args), jobs))
