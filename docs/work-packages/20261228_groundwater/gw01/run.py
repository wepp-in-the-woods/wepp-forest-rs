"""Run explicit GW1 cases only, from a directory containing the two pinned binaries."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from prepare import deck, roots


def run(home, x, threads, tag):
    span, key, mode = tag.split("-")
    case = home[key]
    path = x / tag
    path.mkdir()
    runs = path / "runs"
    runs.mkdir()
    pilot = span == "pilot"
    assert span in ("pilot", "full", "trace")
    control = "D10" if key == "K2" else key
    source = (
        x / (control + "-7")
        if span == "trace"
        else x / (key + "-passes")
        if pilot
        else case / "output"
    )
    (path / "output").symlink_to(source)
    if span == "trace" and (key == "K2" or mode != "local"):
        (path / "anchor.csv").symlink_to(x / f"trace-{control}-local" / "source.csv")
    name = deck(key)
    for src in (case / "runs").iterdir():
        if src.name != name:
            (runs / src.name).symlink_to(src)
    config = (case / "runs" / name).read_text()
    if span == "trace":
        config = config.replace("years = 46", "years = 7").replace(
            "years = 13", "years = 7"
        )
    if pilot:
        assert config.count("years = 46") == 1
        config = config.replace("years = 46", "years = 13")
    (runs / name).write_text(config)
    (path / "gw-case.txt").write_text(mode + "\n")
    exe = (
        "baseline"
        if mode == "clean"
        else "observer"
        if span == "trace"
        else "diagnostic"
    )
    cmd = [
        "/usr/bin/time",
        "-o",
        "time.csv",
        "-f",
        "%e,%U,%S,%M",
        str(x / exe),
        "watershed",
        f"runs/{name}",
        "out",
        "--threads",
        str(threads),
        "--pass-memory-mib",
        "4096",
    ]
    with (path / "stdout").open("w") as f, (path / "stderr").open("w") as e:
        p = subprocess.run(cmd, stdout=f, stderr=e, cwd=path, check=False)
    print(tag, p.returncode, (path / "time.csv").read_text().strip(), flush=True)
    if p.returncode:
        print((path / "stderr").read_text()[-500:], flush=True)
    return p.returncode


if __name__ == "__main__":
    a, b, x = (Path(p).resolve() for p in sys.argv[1:4])
    with ThreadPoolExecutor(int(sys.argv[4])) as pool:
        codes = list(
            pool.map(lambda t: run(roots(a, b), x, int(sys.argv[5]), t), sys.argv[6:])
        )
        assert not any(codes)
