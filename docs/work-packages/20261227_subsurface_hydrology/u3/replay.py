"""Run the two isolated replay checks twice and preserve their ledgers and costs."""

import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from record import ARCH, GROUP, PROFILES, checksame, path

# isort: split
from pin import digest


def fingerprint(root, files):
    listing = "".join(f"{digest(p)}  {p.relative_to(root)}\n" for p in sorted(files))
    return hashlib.sha256(listing.encode()).hexdigest()


def directory(root, b, h):
    return path(root, "localplane" if h == 1 else "local", b, h, "D")


def job(root, pair):
    b, h = pair
    home = directory(root, b, h)
    ref = directory(GROUP, b, h) if h == 1 else path(ARCH, "flux", b, h, "D")
    assert checksame(home, ref) == 11
    assert (home / "exit").read_text().strip() == "0"
    tapes = sorted(home.glob("*.bin"))
    assert len(tapes) == 21 * max(int(p.stem[-3:]) for p in tapes)
    run(root, f"{b}-{h}", tapes)
    print(b, h, len(tapes), "cell-days verified", flush=True)


def run(root, name, arguments):
    exe = root / "bench/model/target/release/wepp-forest-rs"
    for attempt in ["first", "repeat"]:
        work = root / attempt / name
        work.mkdir(parents=True)
        with (work / "hour.csv").open("wb") as out, (work / "audit").open("wb") as log:
            subprocess.run(
                [
                    "/usr/bin/time",
                    "-o",
                    work / "cost",
                    "-f",
                    "%e %U %S %M",
                    exe,
                    *arguments,
                ],
                check=True,
                stdout=out,
                stderr=log,
            )
    for file in ["hour.csv", "audit"]:
        assert digest(root / "first" / name / file) == digest(
            root / "repeat" / name / file
        )


def pulse(root):
    run(root, "synthetic", [])
    tapes = sorted(directory(root, "blackwood", 101).glob("1997-002-01[678].bin"))
    assert len(tapes) == 3
    for mode in ["original", "bound"]:
        run(root, mode, [mode, *tapes])
        log = (root / "first" / mode / "audit").read_bytes().splitlines(keepends=True)
        assert len(log) == 3555
        assert sum(line.startswith(b"WAVE,") for line in log) == 3528


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    with ThreadPoolExecutor(7) as pool:
        list(pool.map(lambda pair: job(root, pair), PROFILES))
    pulse(root)
