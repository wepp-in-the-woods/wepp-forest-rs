"""Measure input preparation, compare a demanding hill with production, and tabulate matched costs."""

import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
from stage import HERE, deck, put, sha


def repeat(gw, project, x):
    dest = x / "repeat_inputs"
    cmd = [
        "/usr/bin/time",
        "-f",
        "%e,%U,%S,%M",
        "-o",
        x / "prep.time",
        sys.executable,
        "-B",
        HERE / "stage.py",
        gw,
        project,
        dest,
    ]
    subprocess.run(cmd, check=True)
    for name in ["cases.csv", "assignments.csv", "inputs.sha256"]:
        assert sha(dest / "results" / name) == sha(x / "results" / name)
    for file in (dest / "inputs").glob("*/*"):
        assert sha(file) == sha(x / file.relative_to(dest))


def wet(gw, x):
    h = 790
    data = []
    for role in ["production", "A", "D0"]:
        a = "A" if role == "production" else role
        solver = (
            gw / "full/candidate"
            if role == "production"
            else x / "fresh/target/release/wepp-forest-rs"
        )
        ref = x / a / str(h)
        folder = x / "wet" / role
        folder.mkdir(parents=True)
        if role != "production":
            shutil.copyfile(ref / "fractions", folder / "fractions")
        src = x / "inputs" / deck(a)
        with (folder / "pass.hbp").open("xb") as out, (folder / "log").open("x") as log:
            subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "%e,%U,%S,%M",
                    "-o",
                    folder / "time",
                    "taskset",
                    "-c",
                    "9",
                    solver,
                    "write-pass",
                    src / f"p{h}.run.toml",
                ],
                stdout=out,
                stderr=log,
                cwd=folder,
                check=True,
            )
        wall, user, kernel, rss = map(float, (folder / "time").read_text().split(","))
        for f in (
            ["pass.hbp"] if role == "production" else ["pass.hbp", "terminal", "water"]
        ):
            assert sha(folder / f) == sha(ref / f), (a, f)
        data.append(
            {
                "role": role,
                "hill": h,
                "solver_sha": sha(solver),
                "wall_s": wall,
                "cpu_s": user + kernel,
                "rss_kib": int(rss),
                "hbp": sha(folder / "pass.hbp"),
            }
        )
        print(role, wall, user + kernel, int(rss), flush=True)
    put(pd.DataFrame(data), x / "results/wet.csv")


def scores(x):
    res = x / "results"
    net = pd.read_csv(res / "network_cost.csv", dtype={"trial": str})
    assert net.groupby("arm").output_sha.nunique().eq(1).all()
    for a in ("A", "D0"):
        assert sorted(net[net.arm == a].trial) == ["1", "2", "3", "4", "5", "main"]
    times = pd.read_csv(res / "hill_cost.csv")
    cases = pd.read_csv(res / "handoff.csv")
    wall, u, k, rss = map(float, (x / "prep.time").read_text().split(","))
    stats = [
        {
            "scope": "producer",
            "arm": "all",
            "n": 1,
            "wall_s": wall,
            "cpu_s": u + k,
            "rss_kib": int(rss),
        }
    ]
    for a in ("A", "D0"):
        h = times[times.arm == a]
        assert len(h) == 864
        stats.append(
            {
                "scope": "hill batch",
                "arm": a,
                "n": 864,
                "wall_s": float((x / f"{a}.elapsed").read_text()),
                "cpu_s": h.cpu_s.sum(),
                "rss_kib": h.rss_kib.max(),
                "bytes": cases[cases.arm == a].bytes.sum(),
            }
        )
        r = net[(net.arm == a) & (net.trial != "main")]
        stats.append(
            {
                "scope": "network",
                "arm": a,
                "n": len(r),
                "wall_s": r.wall_s.median(),
                "cpu_s": (r.user_s + r.system_s).median(),
                "rss_kib": r.rss_kib.max(),
                "bytes": r.output_bytes.max(),
            }
        )
    put(pd.DataFrame(stats), res / "cost.csv")
    table = net.pivot(index="trial", columns="arm", values="wall_s").loc[
        list("12345"), ["A", "D0"]
    ]
    table["ratio"] = table.D0 / table.A
    put(table.reset_index(), res / "pairs.csv")
    print(pd.DataFrame(stats).to_string(index=False), table)


if __name__ == "__main__":
    action = sys.argv[1]
    params = [Path(p).resolve() for p in sys.argv[2:]]
    {"producer": repeat, "wet": wet, "scores": scores}[action](*params)
