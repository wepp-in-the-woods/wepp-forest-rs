"""Run the D6 research binary against matched profiles in fresh scratch."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d6"))
from geometry import expand
from panel import digest

ARC = Path("/workdir/scratch/forest-coupled.JQmX9iGq")
BIN = ARC / "candidate/model/target/release/wepp-forest-rs"


def case(w, trial, b, h):
    return w / trial / b / str(h) / "D/candidate"


def run(w, trial, b, h, grid, steps, spacing, stocks=None):
    assert (
        digest(BIN)
        == "5d20f230f4f96168e70c8361cd1ec16f2d5cdb3103f3405099426558cd73fdfc"
    )
    p = case(w, trial, b, h)
    src = case(ARC, grid, b, h) / "runs"
    deck = p / "runs"
    deck.mkdir(parents=True)
    for f in src.iterdir():
        dest = deck / f.name
        if b == "blackwood" and f.name.endswith(".toml"):
            dest.write_text(f.read_text().replace("years = 46", "years = 18"))
        elif trial in ("eighth", "fine4") and f.suffix in [".slp", ".man", ".sol"]:
            continue
        else:
            dest.symlink_to(f.resolve())
    if trial in ("eighth", "fine4"):
        assert len(
            expand(src, deck, h, Fraction(1, 8 if trial == "eighth" else 4))
        ) == 2 * int((src / f"p{h}.slp").read_text().splitlines()[1])
    for name, value in [
        ("study-arm", "partial"),
        ("inflow", "same"),
        ("trial", "room"),
        ("sync", f"{spacing} {steps} integrated"),
    ]:
        (p / name).write_text(value + "\n")
    (p / "discharge").touch()
    if not trial.startswith("fine"):
        (p / "layers").touch()
    if stocks is not None:
        np.savetxt(p / "stocks", stocks.reshape(-1, 2), fmt="%.17g")
    cmd = [
        "/usr/bin/time",
        "-f",
        "cost %e %U %S %M",
        BIN,
        "hillslopes",
        p / "hills" / str(h),
        deck / f"p{h}.run.toml",
        "--threads",
        "1",
    ]
    with (p / "err").open("xb") as err:
        rc = subprocess.run(
            cmd, cwd=p, stdout=subprocess.DEVNULL, stderr=err, check=False
        ).returncode
    (p / "exit").write_text(str(rc) + "\n")
    print(trial, h, rc, flush=True)
    assert not rc, p


def baseline(w):
    jobs = [(w, g, "blackwood", 101, g, 8, 0.5) for g in ["flux", "half"]]
    jobs.extend(
        (w, t, "cedar", h, "quarter", 16, 0.125)
        for h in [381, 681]
        for t in ["eighth", "quarter"]
    )
    with ThreadPoolExecutor(len(jobs)) as pool:
        list(pool.map(lambda args: run(*args), jobs))


if __name__ == "__main__":
    baseline(Path(sys.argv[1]).resolve())
