"""Manual channel-only treatment runner. Never edit an archived input."""

import csv
import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
D10 = "3c780e589eb169046b88883410a2918d7b3209f3b9f9db323427e3a5b2175399"


def read_grid():
    with (HERE / "grid.csv").open() as stream:
        return {r["run"]: r for r in csv.DictReader(stream)}


def stage(case, work, row):
    path = work / row["run"]
    path.mkdir()
    (path / "output").symlink_to(work / "passes")
    runs = path / "runs"
    shutil.copytree(case / "runs", runs)
    file = runs / "width.toml"
    content = file.read_text()
    assert content.count("years = 46") == 1
    content = content.replace("years = 46", "years = 13")
    for section, names, default in [
        ("channel_sediment", ["settling_factor", "remobilization_share"], [1, 1]),
        (
            "r3_response",
            [
                "loose_critical_ratio",
                "onset_ratio",
                "pickup_limit_ratio",
                "settling_exponent",
            ],
            [1, 1, 1, 0],
        ),
    ]:
        values = [float(row[k]) for k in names]
        if values != default:
            content += f"\n[inputs.{section}]\n"
            content += "".join(
                f"{k} = {v}\n" for k, v in zip(names, values, strict=True)
            )
    file.write_text(content)
    if (row["k_multiplier"], row["critical_pa"]) != ("1", "19"):
        channel = runs / "pw0.chn"
        lines = channel.read_text().splitlines(keepends=True)
        assert len(lines) == 3154
        for i in range(12, len(lines), 10):
            assert lines[i].split() == ["0.04", "1e-06", "19.0", "900.00000", "0.00010"]
            lines[i] = lines[i].replace(
                "1e-06 19.0",
                f"{float(row['k_multiplier']) * 1e-6:.12g} {float(row['critical_pa'])}",
            )
        channel.write_text("".join(lines))
    return path


def main(root, work, jobs, threads, names):
    case = root / "base/blackwood/D-both"
    exe = root / "route"
    assert hashlib.sha256(exe.read_bytes()).hexdigest() == D10
    grid = read_grid()
    if names != ["control"]:
        budget = (work / "control/out/sediment_budget.csv").read_bytes()
        assert len(budget.splitlines()) == 4750 and (
            case / "out/sediment_budget.csv"
        ).read_bytes().startswith(budget)

    def run(name):
        path = stage(case, work, grid[name])
        with (
            (path / "route.log").open("w") as stdout,
            (path / "route.err").open("w") as stderr,
        ):
            res = subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "cost %e %U %S %M",
                    exe,
                    "watershed",
                    "runs/width.toml",
                    "out",
                    "--threads",
                    str(threads),
                    "--pass-memory-mib",
                    "4096",
                ],
                cwd=path,
                check=False,
                stdout=stdout,
                stderr=stderr,
            )
        print(name, res.returncode, flush=True)
        return res.returncode

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        assert not sum(list(pool.map(run, names)))


if __name__ == "__main__":
    main(
        Path(sys.argv[1]).resolve(),
        Path(sys.argv[2]).resolve(),
        int(sys.argv[3]),
        int(sys.argv[4]),
        sys.argv[5:],
    )
