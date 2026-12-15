"""Route identical 1980–92 hillslope passes through private channel decks."""

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

src, work, forest = (Path(s).resolve() for s in sys.argv[1:4])
repo = Path(__file__).resolve().parents[3]
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
passes = list((src / "output").glob("H*.hbp"))
assert len(passes) == 586
# The two zero-K runs test for sediment without a channel or hillslope source.
# A decade reduction tests the scale of the response at archived shear.
trials = {
    "t19": (19, "1e-06"),
    "t10": (10, "1e-06"),
    "off19": (19, "0"),
    "off10": (10, "0"),
    "low19": (19, "1e-07"),
}


def stage(dest, shear, k):
    runs = dest / "runs"
    runs.mkdir(parents=True)
    (dest / "output").mkdir()
    for path in passes:
        (dest / "output" / path.name).symlink_to(path)
    for path in (src / "runs").iterdir():
        target = runs / path.name
        if path.name not in ("pw0.chn", "pw0.sol"):
            target.symlink_to(path)
            continue
        lines = path.read_bytes().splitlines(keepends=True)
        start, step, field = (12, 10, 2) if path.suffix == ".chn" else (3, 3, 7)
        indices = [i for i in range(start, len(lines), step) if lines[i].strip()]
        assert len(indices) == 306
        for i in indices:
            tokens = list(re.finditer(rb"\S+", lines[i]))
            left, right = tokens[field - 1 : field + 1]
            assert float(left[0]) == 1e-6 and float(right[0]) == 19
            value = right[0] if shear == 19 else str(shear).encode()
            lines[i] = (
                lines[i][: left.start()]
                + k.encode()
                + lines[i][left.end() : right.start()]
                + value
                + lines[i][right.end() :]
            )
        target.write_bytes(b"".join(lines))


def run(job):
    model, name = job
    dest = work / model / name
    stage(dest, *trials[name])
    deck = dest / "runs/pw0.run"
    if model == "forest":
        with deck.open("rb") as f, (dest / "log").open("wb") as log:
            subprocess.run(
                [forest],
                cwd=deck.parent,
                stdin=f,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
                env=env,
            )
        assert (dest / "output/ebe_pw0.txt").is_file()
    else:
        binary = (
            work / "observer" if model == "trace" else repo
        ) / "target/release/wepp-forest-rs"
        with (dest / "log").open("wb") as log:
            subprocess.run(
                [
                    binary,
                    "watershed",
                    deck,
                    dest / "routed",
                    "--threads",
                    "5",
                    "--forest-sources",
                ],
                stderr=log,
                check=True,
                env=env,
            )
        for file in ("chan.out", "chanwb.out"):
            assert (dest / "routed" / file).read_bytes() == (
                src / "routed" / file
            ).read_bytes()
        if name == "t19":
            assert (dest / "routed/water_events.csv").read_bytes() == (
                src / "routed/water_events.csv"
            ).read_bytes()
    print(model, name, "complete", flush=True)


jobs = (
    [("forest", "t19"), ("forest", "t10")]
    + [("rust", name) for name in trials]
    + [("trace", "t19"), ("trace", "t10")]
)
with ThreadPoolExecutor(9) as pool:
    list(pool.map(run, [job for job in jobs if job[0] in sys.argv[4:]]))
