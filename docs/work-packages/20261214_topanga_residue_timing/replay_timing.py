"""Apply the timing experiments in scratch builds on the original staged decks."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path[:0] = [
    str(root / "20261214_topanga_mutations"),
    str(root / "20261214_topanga_cover"),
]
from probe import CASES, DATES
from replay import ENV, forest

MODES = ["legacy", "uniform", "input", "rain", "retain"]


def run(src):
    deck = f"p{src.parent.name[1:]}.run"
    key = src.relative_to(census / "cases")
    if engine == "forest":
        dst = work / "forest" / key
        runs = dst / "runs"
        shutil.copytree(src / "runs", runs, ignore=shutil.ignore_patterns("census.csv"))
        (dst / "output").mkdir()
        forest(work / "native/src/wepp_hill", dst, runs / deck)
        assert (runs / "hour.bin").stat().st_size == len(DATES) * 37 * 4
        for name in ["census.csv", "hour.bin"]:
            shutil.move(runs / name, dst / name)
        shutil.move(
            dst / "output" / f"H{src.parent.name[1:]}.element.dat", dst / "element.dat"
        )
        shutil.rmtree(dst / "output")
        shutil.rmtree(runs)
        return
    for mode in MODES:
        dst = work / mode / key
        dst.mkdir(parents=True, exist_ok=True)
        opt = dict(ENV, OBSERVE=str(dst / "daily.bin"), TIMING=mode)
        opt.pop("CAPACITY", None)
        result = subprocess.run(
            [work / "target/release/wepp-forest-rs", "run", deck, "--output", "daily"],
            cwd=src / "runs",
            env=opt,
            capture_output=True,
            check=False,
        )
        if result.returncode:
            raise RuntimeError((key, mode, result.stderr[-500:]))
        assert result.stdout.count(b"\n") == len(DATES) + 1
        (dst / "events.csv").write_bytes(result.stderr)
        if mode == "legacy":
            daily = subprocess.check_output(
                [work / "plain", "run", deck, "--output", "daily"],
                cwd=src / "runs",
                env=ENV,
            )
            assert daily == result.stdout, key


if __name__ == "__main__":
    engine = sys.argv[1]
    assert engine in ["rust", "forest"]
    work, census = map(Path, sys.argv[2:4])
    cases = [
        p.parent / case
        for p in sorted((census / "cases").glob("*/*/cover-plus"))
        for case in CASES
    ]
    assert len(cases) == 792
    with ThreadPoolExecutor(int(sys.argv[4])) as pool:
        for i, _ in enumerate(pool.map(run, cases), 1):
            if i % 75 == 0:
                print(i, flush=True)
