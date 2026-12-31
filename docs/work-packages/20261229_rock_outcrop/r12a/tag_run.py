"""Observe existing R3 exchanges without changing their physical inputs or outputs."""

import csv
import datetime
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "20261228_groundwater/gw8"))
from bench import fingerprint

work = Path(os.environ["X"]).resolve()
archive = Path(os.environ["PREV"]).resolve()
solver = work / "probe/target/release/wepp-forest-rs"
with (here.parent / "r12/results/episodes.csv").open() as stream:
    episodes = list(csv.DictReader(stream))


def replay(a):
    path = archive / "network" / a
    dest = work / ("tag-" + a)
    dest.mkdir()
    # Tag only material already on the bed before the first day of a threshold run.
    starts = [
        (datetime.date.fromisoformat(r["first"]) - datetime.date(1980, 1, 1)).days
        for r in episodes
        if r["model"] == a
    ]
    (dest / "starts.txt").write_text("".join(f"{n}\n" for n in sorted(starts)))
    with (dest / "log").open("x") as log:
        subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "%e,%U,%S,%M",
                "-o",
                "time",
                solver,
                "watershed",
                path / "runs/pw0.run.toml",
                dest / "output",
                "--threads",
                "6",
                "--pass-memory-mib",
                "4096",
            ],
            cwd=dest,
            stderr=log,
            check=True,
        )


def verify(a):
    path = archive / "network" / a
    orig = path / "main/output"
    dest = work / ("tag-" + a) / "output"
    reference = json.loads((path / "main/verified.json").read_bytes())["digest"]
    assert reference == fingerprint(orig)

    def listing(directory):
        return {p.relative_to(directory) for p in directory.rglob("*") if p.is_file()}

    assert listing(orig) == listing(dest)
    counts = {"identical": 0, "identity_only": 0}
    binary = hashlib.sha256(solver.read_bytes()).hexdigest()
    control = (work / "retry.sha").read_text().strip()
    for file in sorted(listing(orig)):
        new = (dest / file).read_bytes()
        old = (orig / file).read_bytes()
        if new == old:
            counts["identical"] += 1
            continue
        assert file.name.endswith(
            ("groundwater.restart.json", "channel.replay.json")
        ), file
        rest = file.with_name(
            file.name.replace("channel.replay", "groundwater.restart")
        )
        x, y = [json.loads((p / rest).read_bytes()) for p in [dest, orig]]
        for obj, sha, directory in [(x, binary, dest), (y, control, orig)]:
            assert obj["watershed"]["values"][7] == sha
            assert obj["restart"]["values"][1] == obj["watershed"]["sha256"]
            replay_file = directory / file.with_name(
                file.name.replace("groundwater.restart", "channel.replay")
            )
            assert (
                obj["restart"]["values"][6]
                == hashlib.sha256(replay_file.read_bytes()).hexdigest()
            ), replay_file
        for left, right in [
            (binary, control),
            (x["watershed"]["sha256"], y["watershed"]["sha256"]),
            (x["restart"]["values"][6], y["restart"]["values"][6]),
            (x["restart"]["sha256"], y["restart"]["sha256"]),
        ]:
            new = new.replace(left.encode(), right.encode())
        assert new == old, file
        counts["identity_only"] += 1
    result = dict(
        model=a, tagged=fingerprint(dest), original=reference, probe=binary, **counts
    )
    print(result, flush=True)
    return result


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1:] != ["verify"]:
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(replay, ["E", "C", "F"]))
    checks = [verify(a) for a in "FEC"]
    (here / "results/probes.json").write_text(json.dumps(checks, indent=2) + "\n")
