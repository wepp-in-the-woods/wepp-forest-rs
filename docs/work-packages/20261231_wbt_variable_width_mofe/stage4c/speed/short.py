"""Bounded release screens. One frozen climate year, no altered material or sediment settings."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

x = Path(os.environ["X"]).resolve()
z = Path(os.environ["Z"]).resolve()
hills = [549, 547, 548, 350, 581, 31]


def run(job, years=1):
    model, arm, i = job
    exe = Path(os.environ["R"]) if model == "ref" else z / model
    if exe.is_dir():
        exe = exe / "target/release/wepp-forest-rs"
    src = x / arm / str(i)
    dest = z / ("runs" if years == 1 else f"years{years}") / model / arm / str(i)
    dest.mkdir(parents=True)
    for f in [
        f"p{i}.slp",
        f"p{i}.man",
        f"p{i}.soil.yaml",
        f"p{i}.cli",
        "pmetpara.txt",
        "frost.txt",
    ]:
        (dest / f).symlink_to((src / f).resolve(strict=True))
    control = (src / "run.toml").read_text()
    assert control.count("years = 46") == 1
    (dest / "run.toml").write_text(control.replace("years = 46", f"years = {years}"))
    cmd = [
        "/usr/bin/time",
        "-o",
        "time",
        "-f",
        "%e,%U,%S,%M",
        "timeout",
        "-k",
        "3",
        "120",
        exe,
        "hillslopes",
        "output",
        "run.toml",
        "--threads",
        "1",
    ]
    with (dest / "log").open("w") as log:
        proc = subprocess.run(cmd, cwd=dest, stdout=log, stderr=log)
    (dest / "status").write_text(str(proc.returncode))
    print(
        model,
        arm,
        i,
        proc.returncode,
        (dest / "time").read_text().splitlines()[-1],
        flush=True,
    )


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        list(
            pool.map(
                run,
                [
                    (model, arm, i)
                    for model in sys.argv[1:]
                    for arm in ["g2", "rect"]
                    for i in hills
                ],
            )
        )
