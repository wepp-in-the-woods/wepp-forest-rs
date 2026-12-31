"""Matched D6 source hills. One worker per release process, six arms per hill."""

import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from grades import grades
from prepare import HERE, SPEED

sys.path.insert(0, str(HERE.parent / "d6_speed"))
from run_speed import BIN, BINARY_HASH, REFERENCE, archive, digest, output
from verify_speed import readlog

CASES = [("blackwood", 101), ("blackwood", 561), ("cedar", 381), ("blackwood", 581)]
ARMS = ["base", "fast", "1", "2", "4", "8"]


def executable(root, arm, stage):
    if stage in ("local", "uniform", "reverse", "swap"):
        return root / "grade/model" / BIN, (root / "grade/binary").read_text().strip()
    if arm == "base":
        return REFERENCE / BIN, BINARY_HASH
    build = SPEED / "fast" if arm == "fast" else root / "split"
    return build / "model" / BIN, (build / "binary").read_text().strip()


def run(root, stage, b, h, arm, cpu):
    src = archive(b, h)
    home = root / stage / b / str(h) / "D" / arm
    home.mkdir(parents=True)
    deck = src / "runs"
    name = f"p{h}.run.toml"
    runs = home / "runs"
    short = stage.startswith("wet")
    if short:
        runs.mkdir()
        raw = (deck / name).read_text()
        spec = tomllib.loads(raw)
        years = spec["years"]
        assert raw.count(f"years = {years}") == 1
        (runs / name).write_text(raw.replace(f"years = {years}", "years = 1"))
        for path in spec["inputs"].values():
            if isinstance(path, str):
                (runs / path).symlink_to(deck / path)
    else:
        runs.symlink_to(deck)
    for marker in ["trial", "study-arm", "sync", "inflow"]:
        (home / marker).write_bytes((src / marker).read_bytes())
    if arm.isdigit():
        (home / "volumes").write_text(arm + "\n")
    if stage in ("local", "uniform", "reverse", "swap"):
        factors = (
            grades(deck / f"p{h}.slp", int(arm))[2]
            if stage != "uniform"
            else [1.0] * int(arm)
        )
        if stage == "reverse":
            factors.reverse()
        if stage == "swap":
            factors[0], factors[-1] = factors[-1], factors[0]
        (home / "factors").write_text(" ".join(map(str, factors)) + "\n")
        (home / "sync").write_text("2 8 cascade\n")
    exe, expected = executable(root, arm, stage)
    assert digest(exe) == expected
    (home / "binary").write_text(expected + "\n")
    (home / "core").write_text(str(cpu) + "\n")
    with (home / "err").open("xb") as log:
        rc = subprocess.run(
            [
                "taskset",
                "-c",
                str(cpu),
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                "prlimit",
                "--as=4294967296",
                "--cpu=900",
                "--core=0",
                "--",
                exe,
                "hillslopes",
                home / "hills" / str(h),
                runs / name,
                "--threads",
                "1",
            ],
            check=False,
            cwd=home,
            stderr=log,
            stdout=subprocess.DEVNULL,
        ).returncode
    (home / "exit").write_text(f"{rc}\n")
    assert rc == 0 and digest(exe) == expected, home
    days = 366 if short else 8766 if b == "cedar" else 16802
    if stage in ("local", "uniform", "reverse", "swap"):
        assert "SYNC,false,8," in (home / "err").read_text()
        if arm == "2" and stage == "uniform":
            assert output(home) == output(root / "full1" / b / str(h) / "D" / arm)
        return output(home)
    stats, _ = readlog(home, days, 5 if h == 581 else 1)
    print(stage, b, h, arm, stats["wall_s"], stats["rss_kib"], flush=True)
    files = output(home)
    assert len(files) == 11
    if arm in ["base", "fast", "1"] and not short:
        assert files == output(src), home
    return files


def main(root, stage):
    with ThreadPoolExecutor(24) as pool:
        if stage == "order":
            tasks = [
                pool.submit(run, root, kind, b, h, "8", 12 + i * 2 + j)
                for i, (b, h) in enumerate(CASES[:2])
                for j, kind in enumerate(["reverse", "swap"])
            ]
            for job in tasks:
                assert len(job.result()) == 11
            return
        if stage == "slopes":
            tasks = [
                pool.submit(run, root, kind, b, h, a, i * 6 + 2 * j + k)
                for i, (b, h) in enumerate(CASES[:-1])
                for j, a in enumerate(["2", "4", "8"])
                for k, kind in enumerate(["uniform", "local"])
            ]
            for job in tasks:
                assert len(job.result()) == 11
            return
        jobs = {}
        for i, (b, h) in enumerate(CASES):
            for j, arm in enumerate(ARMS):
                cpu = i * 6 + (j + int(stage[-1])) % 6
                jobs[b, h, arm] = pool.submit(run, root, stage, b, h, arm, cpu)
        for b, h in CASES:
            files = [jobs[b, h, a].result() for a in ARMS]
            assert files[0] == files[1] == files[2]


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2])
