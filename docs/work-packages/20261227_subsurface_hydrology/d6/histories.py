"""Offline single-hill histories. Keep failed and incomplete records in scratch."""

import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from panel import ARCHIVE, HERE

TRACES = {
    ("blackwood", 101),
    ("blackwood", 561),
    ("blackwood", 581),
    ("blackwood", 1),
    ("cedar", 1),
    ("cedar", 341),
    ("cedar", 381),
    ("cedar", 421),
}


def start(w, group, b, h, m, arm, steps=8, binary_arm=None):
    base = w / group / b / str(h) / m / arm
    base.mkdir(parents=True)
    src = (
        ARCHIVE / b / f"{m}-room/runs"
        if group in ("source", "retry")
        else w / "decks" / b / str(h) / m
    )
    (base / "runs").symlink_to(src)
    for filename, text in [
        ("trial", "room"),
        ("inflow", "top" if arm == "legacy" else "same"),
        ("study-arm", "partial"),
        ("sync", f"{2 if group == 'source' else 0.5} {steps} integrated"),
    ]:
        (base / filename).write_text(text + "\n")
    if group == "screen":
        (base / "probe").touch()
    elif (
        (b, h) in TRACES
        and m == "D"
        and not (group == "source" and b == "blackwood" and h in (101, 561))
    ):
        (base / "layers").touch()
    binary = w / (binary_arm or arm) / "model/target/release/wepp-forest-rs"
    assert "Finished" in (w / (binary_arm or arm) / "build.log").read_text()
    with (base / "err").open("xb") as f:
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
        rc = subprocess.run(
            cmd, check=False, cwd=base, stderr=f, stdout=subprocess.DEVNULL
        ).returncode
    (base / "exit").write_text(str(rc) + "\n")
    print(b, h, m, arm, rc, flush=True)


def jobs(w, g):
    with (HERE / "panel.csv").open() as s:
        rows = sorted(
            csv.DictReader(s),
            key=lambda r: float(r["length_m"]) * int(r["years"]),
            reverse=True,
        )
    for r in rows:
        b, h = r["basin"], int(r["hill"])
        if g == "screen":
            yield w, g, b, h, "D", "candidate"
        else:
            for a in ["candidate", "legacy"]:
                for m in "DS":
                    yield w, g, b, h, m, a


if __name__ == "__main__":
    w, g, n = sys.argv[1:]
    with ThreadPoolExecutor(int(n)) as pool:
        list(pool.map(lambda x: start(*x), jobs(Path(w), g)))
