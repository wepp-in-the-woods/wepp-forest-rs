"""Optional convergence diagnostics. Never write over a rejected production history."""

import csv
import os
import subprocess
import sys
from pathlib import Path

from stage import HERE, sha

work = Path(sys.argv[1]).resolve()
model = work / "refine/target/release/wepp-forest-rs"


def run(folder, name, args):
    with (
        (folder / f"{name}.log").open("xb") as log,
        (folder / f"{name}.err").open("xb") as err,
    ):
        subprocess.run(
            ["/usr/bin/time", "-f", "cost %e %U %S %M", *args],
            cwd=folder,
            stdout=log,
            stderr=err,
            check=True,
        )


def trial(case, i):
    error = (case / f"{i}.err").read_text()
    assert (
        case.name.startswith("D-")
        and "erosion.wave1.flux_closure" in error
        and "published=false" in error
    )
    target = case / "retry"
    for p in ["output", "hills"]:
        (target / p).mkdir(exist_ok=True, parents=True)
    path = target / "hills" / str(i)
    run(
        target,
        str(i),
        [model, "hillslopes", path, case / f"runs/p{i}.run.toml", "--threads", "1"],
    )
    f = path / f"H{i}.hbp"
    os.link(f, target / "output" / f.name)


def finish(case):
    with (HERE / "inputs.csv").open() as f:
        (row,) = [
            r
            for r in csv.DictReader(f)
            if r["basin"] == case.parent.name
            and r["mode"] + "-" + r["case"] == case.name
        ]
    names = [f"H{i}.hbp" for i in range(1, int(row["hills"]) + 1)]
    black = case.parent.name == "blackwood"
    deck = "width.toml" if black else "pw0.run.toml"
    dest = case
    if any(not (case / "output" / p).is_file() for p in names):
        dest = case / "retry"
        for p in names:
            old = case / "output" / p
            new = dest / "output" / p
            if old.exists():
                if not new.exists():
                    os.link(old, new)
                assert old.samefile(new)
            else:
                assert new.is_file(), p
        if not (dest / "runs").exists():
            (dest / "runs").mkdir()
            for f in (case / "runs").iterdir():
                (dest / "runs" / f.name).symlink_to(f.resolve())
            # Run file paths resolve against their own directory.
            for f in (case / "runs").glob("*.toml"):
                new = dest / "runs" / f.name
                new.unlink()
                new.write_bytes(f.read_bytes())
        assert all(
            sha(f) == sha(dest / "runs" / f.name) for f in (case / "runs").iterdir()
        )

    def route(binary, name):
        run(
            dest,
            "route" if name == "out" else name,
            [
                binary,
                "watershed",
                "runs/" + deck,
                name,
                "--threads",
                "10",
                "--pass-memory-mib",
                "4096",
            ],
        )

    if dest != case and not (dest / "out/sediment_budget.csv").exists():
        route(work / "model", "out")
    assert (dest / "out/sediment_budget.csv").exists()
    if black:
        if not (dest / "blocks/sediment_budget.csv").exists():
            route(model, "blocks")
        for p in ["interchange/chanwb.parquet", "sediment_budget.csv"]:
            assert sha(dest / "out" / p) == sha(dest / "blocks" / p), p
    print(dest, flush=True)


if __name__ == "__main__":
    case = work / sys.argv[2]
    if len(sys.argv) > 3:
        trial(case, int(sys.argv[3]))
    else:
        finish(case)
