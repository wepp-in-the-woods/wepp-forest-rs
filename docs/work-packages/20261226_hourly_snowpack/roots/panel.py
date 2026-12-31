"""Replay distributed and standard controls and a soil hydraulic comparison."""

import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

PACKAGE = Path(__file__).resolve().parents[1]
RUNS = {"cedar": "wa/warming-championship", "blackwood": "gr/graceful-ratification"}


def restore(deck, entries):
    """Restore vertical saturated K and the horizontal multiplier on matched intervals."""
    lines = deck.read_text().splitlines()
    i = lines.index("Any comments:") + 1
    assert lines[i].split() == [str(len(entries)), "1"]
    i += 1
    for r in entries.sort_values("ofe").itertuples():
        key = r.mapping.split("-")[0]
        src = Path("/wc1/runs") / RUNS[r.basin] / f"soils/{key}.sol"
        assert hashlib.sha256(src.read_bytes()).hexdigest() == r.sha256
        layers = [
            s.split()
            for s in src.read_text()
            .split("Any comments:")[1]
            .strip()
            .splitlines()[2:-1]
        ]
        count = int(lines[i].split("'")[4].split()[0])
        i += 1
        for j in range(count):
            a = lines[i].split()
            b = next(b for b in layers if float(b[0]) >= float(a[0]))
            assert all(float(a[k]) == float(b[k]) for k in [1, 4, 5, 10])
            a[2:4] = b[2:4]
            lines[i] = " ".join(a)
            i += 1
        i += 1
    assert i == len(lines)
    return "\n".join(lines) + "\n"


def launch(task):
    _, binary, home, h, reference = task
    out = home / f"hills/{h}"
    hbp = out / f"H{h}.hbp"
    with (home / f"{h}.log").open("x") as log, (home / f"{h}.err").open("x") as err:
        subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                binary,
                "hillslopes",
                out,
                home / f"runs/p{h}.run.toml",
                "--threads",
                "1",
            ],
            cwd=home,
            stdout=log,
            stderr=err,
            check=True,
        )
    if reference:
        assert hbp.read_bytes() == reference.read_bytes()
    print(home.parent.name, home.name, h, flush=True)


def main(prior, work, jobs):
    tasks = []
    maps = pd.read_csv(PACKAGE / "conductivity/inputs.csv")
    for (basin, mode), group in maps.groupby(["basin", "mode"]):
        old = prior / basin / f"{mode}-same"
        audit = pd.read_csv(prior / f"daily/{basin}/{mode}-same/audit.csv").set_index(
            "hill"
        )
        for arm in ["prepared", "source"]:
            home = work / basin / f"{mode}-{arm}"
            runs = home / "runs"
            runs.mkdir(parents=True)
            for name in ["study-arm", "inflow"]:
                (home / name).symlink_to(old / name)
            for path in (old / "runs").iterdir():
                if arm == "source" and path.suffix == ".sol":
                    h = int(path.stem[1:])
                    (runs / path.name).write_text(restore(path, group[group.hill == h]))
                else:
                    (runs / path.name).symlink_to(path)
            for h, row in audit.iterrows():
                reference = old / f"hills/{h}/H{h}.hbp" if arm == "prepared" else None
                tasks.append(
                    (
                        row.cpu_s,
                        work / "model/target/release/wepp-forest-rs",
                        home,
                        h,
                        reference,
                    )
                )
    tasks.sort(key=lambda t: (t[3] == 1, t[0]), reverse=True)
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(launch, tasks))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), int(sys.argv[3]))
