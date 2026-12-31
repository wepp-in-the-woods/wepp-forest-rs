"""Paired field and synthetic histories, one worker per run."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from make import ARCH, digest

FIELDS = [
    ("cedar", 381),
    ("cedar", 681),
    ("blackwood", 101),
    ("blackwood", 161),
    ("blackwood", 561),
]


def launch(w, g, b, h, mode, src=None):
    path = w / g / b / str(h) / mode / "candidate"
    path.mkdir(parents=True)
    (path / "runs").symlink_to(src or ARCH / "decks" / b / str(h) / mode)
    for k, v in [
        ("inflow", "same"),
        ("study-arm", "partial"),
        ("trial", "room"),
        ("sync", "0.5 8 integrated"),
    ]:
        (path / k).write_text(v + "\n")
    if not g.endswith("cascade"):
        (path / "discharge").touch()
    if g.startswith("local"):
        (path / "fallback").touch()
    if g == "localwide":
        (path / "whole").touch()
    if g in ("localtwo", "localall"):
        (path / g).touch()
    if mode == "D":
        (path / "layers").touch()
    binary = w / "model/target/release/wepp-forest-rs"
    (path / "binary").write_text(digest(binary) + "\n")
    with (path / "err").open("xb") as f:
        rc = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                binary,
                "hillslopes",
                path / "hills" / str(h),
                path / "runs" / f"p{h}.run.toml",
                "--threads",
                "1",
            ],
            cwd=path,
            stderr=f,
            stdout=subprocess.DEVNULL,
            check=False,
        ).returncode
    (path / "exit").write_text(str(rc) + "\n")
    print(g, b, h, mode, rc, flush=True)
    return rc


def mixed(w, g, mode):
    src = ARCH / "decks/blackwood/101" / mode
    dst = w / "decks" / g / mode
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.iterdir():
        if f.suffix != ".sol":
            (dst / f.name).symlink_to(f)

    def block(h):
        s = (
            (ARCH / "decks/blackwood" / str(h) / mode / f"p{h}.sol")
            .read_text()
            .split("Any comments:\n")[1]
            .splitlines()[1:]
        )
        return "\n".join(s[: int(s[0].split("'")[4].split()[0]) + 2]) + "\n"

    header = (src / "p101.sol").read_text().split("Any comments:\n")[0]
    blocks = [block(101), block(161).replace("1 10000.0 0.0\n", "1 10000.0 0.00076\n")]
    if g == "deepen":
        blocks.reverse()
    (dst / "p101.sol").write_text(
        header + "Any comments:\n26 1\n" + "".join(x * 13 for x in blocks)
    )
    return dst


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    jobs = [(w, g, b, h, "S") for b, h in FIELDS for g in ("flux", "cascade")]
    jobs += [
        (w, g, "blackwood", 101, m, mixed(w, g, m))
        for g in ("shallow", "deepen")
        for m in "DS"
    ]
    jobs += [(w, "local", b, h, "S") for b, h in FIELDS]
    jobs += [
        (w, "local" + g, "blackwood", 101, "S", w / "decks" / g / "S")
        for g in ["shallow", "deepen"]
    ]
    jobs += [(w, "localrepeat", b, h, "S") for b, h in [FIELDS[0], FIELDS[2]]]
    jobs += [
        (
            w,
            "single",
            b,
            h,
            "S",
            Path("/workdir/scratch/forest-d6.jbgPoGgb/source")
            / b
            / str(h)
            / "S/candidate/runs",
        )
        for b, h in FIELDS
    ]
    with ThreadPoolExecutor(10) as pool:
        for job, code in zip(jobs, pool.map(lambda t: launch(*t), jobs), strict=True):
            _, g, b, h, m, *_ = job
            failure = (
                m == "S" and b == "blackwood" and g in ["flux", "shallow", "deepen"]
            )
            assert code == int(failure), job
            if failure:
                assert (
                    "unsettled standard return"
                    in (w / g / b / str(h) / m / "candidate/err").read_text()
                )
