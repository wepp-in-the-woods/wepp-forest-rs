"""Manual R4c matched full-network screening. Separate CPUs per arm, same CPUs per pair."""

import concurrent.futures as cf
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "20261228_groundwater/read_ahead"))
from measure import fingerprint, sha, watch

# GW8 bench imports gw01, which has its own verify.py. Resolve the read-ahead verifier here.
sys.path.insert(0, str(HERE.parents[1] / "20261228_groundwater/read_ahead"))
from verify import contrast, resume

ARMS = {"A": "2-11", "D0": "12-21"}


def run(inputs, work, a, stage):
    exe = work / stage
    src = inputs / "network" / a
    deck = src / "runs/pw0.run.toml"
    expected = None
    modes = ["annual", "ahead"]
    if (a == "A") != (stage == "base"):
        modes.reverse()
    for mode in modes:
        out = work / f"{stage}-{a}-{mode}"
        out.mkdir()
        cmd = [
            "/usr/bin/time",
            "-o",
            out / "time",
            "-f",
            "%e,%U,%S,%M",
            "taskset",
            "-c",
            ARMS[a],
            exe,
            "watershed",
            deck,
            out / "output",
            "--threads",
            "10",
            "--pass-memory-mib",
            "4096",
        ]
        if mode == "ahead":
            cmd.append("--pass-read-ahead")
        with (out / "stderr").open("wb") as log:
            opens = watch(src / "output", cmd, log)
        assert len(opens) == 864 and len(set(opens.values())) == 1
        if mode == "annual":
            assert opens.total() == 864 * 24
        stamp = fingerprint(out / "output"), sha(out / "stderr")
        if expected is None:
            expected = stamp
        assert stamp == expected
        row = [
            a,
            stage,
            mode,
            ARMS[a],
            sha(exe),
            sha(deck),
            opens.total(),
            opens[b"H1.hbp"],
            *(out / "time").read_text().strip().split(","),
            *stamp,
        ]
        with (out / "trial.csv").open("x") as f:
            csv.writer(f, lineterminator="\n").writerow(row)
        print(*row, flush=True)


def verify(x, w):
    with (HERE.parent / "r4a/results/network.csv").open() as f:
        archived = {r["arm"]: r["output_sha"] for r in csv.DictReader(f)}
    prior = next(
        line.split()[0]
        for line in (HERE.parent / "r4/results/router.sha256").read_text().splitlines()
        if line.endswith("  router")
    )
    with (w / "results/routes.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "arm",
                "build",
                "mode",
                "cpus",
                "binary_sha",
                "deck_sha",
                "opens",
                "per_hill",
                "wall_s",
                "user_s",
                "system_s",
                "peak_kib",
                "output_sha",
                "stderr_sha",
            ]
        )
        for a in ARMS:
            src = x / "network" / a / "main"
            assert fingerprint(src / "output") == archived[a]
            for build in ["base", "compact"]:
                stamps = set()
                for mode in ["annual", "ahead"]:
                    out = w / f"{build}-{a}-{mode}"
                    with (out / "trial.csv").open() as raw:
                        row = next(csv.reader(raw))
                    assert row[4] == sha(w / build)
                    assert row[-2:] == [
                        fingerprint(out / "output"),
                        sha(out / "stderr"),
                    ]
                    assert row[-1] == sha(src / "stderr")
                    stamps.add(tuple(row[-2:]))
                    contrast(src / "output", out / "output", prior, row[4])
                    writer.writerow(row)
                assert len(stamps) == 1


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    x, w = map(Path, sys.argv[1:3])
    stage = sys.argv[3]
    if stage == "verify":
        verify(x, w)
    elif stage == "restart":
        resume(w / "compact", x, w / "restart")
    elif stage in ("base", "compact"):
        with cf.ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(run, x, w, a, stage) for a in ARMS]
            for j in jobs:
                j.result()
    else:
        raise SystemExit("Expected base, compact, verify or restart")
