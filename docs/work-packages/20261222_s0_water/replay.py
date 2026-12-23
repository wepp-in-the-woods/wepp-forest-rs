"""Run manual S0 validation or serial paired release measurements."""

import csv
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261222_profile"))
import timing
from scores import products

# Only the diagnostic completion marker changes. The run file still requests
# the normal pass so that all producer hydrology and reports run.
m = ModuleType("water")
m.__file__ = timing.__file__
s = Path(m.__file__).read_text().replace('dest / "out/H1.hbp"', 'dest / "out/H1.s0"')
s = s.replace(
    "        cmd[3].write_text(text)",
    """        cmd[3].write_text(text)
        if not quality:
            (cmd[3].parent/'report.bits').write_bytes((root.parent/'mask'/str(idx)).read_bytes())""",
)
exec(compile(s, m.__file__, "exec"), m.__dict__)  # noqa: S102 - adapt only the versioned local timing harness
IDS = (*timing.DEVELOPMENT, *timing.CHALLENGE)


def run(root, variant, i):
    d = root / variant / "check" / str(i)
    result = m.run(root / variant, d, i, "distributed", variant == "ref")
    print(variant, i, result, flush=True)
    assert result[-1], d


def series(root, name):
    (cpu,) = os.sched_getaffinity(0)
    with (root / name / "raw.csv").open("x") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "id",
                "rep",
                "order",
                "mode",
                "cpu",
                "sha256",
                "wall_s",
                "cpu_s",
                "rss_kib",
                "exit",
                "complete",
            ]
        )
        for i in IDS:
            expected = products(root / "probe/check" / str(i))
            assert expected
            for rep in range(4):
                for order, mode in enumerate(
                    ("native", "water") if rep % 2 else ("water", "native")
                ):
                    dest = root / name / "runs" / str(i) / str(rep) / mode
                    native = mode == "native"
                    result = m.run(
                        root if native else root / name,
                        dest,
                        i,
                        "native" if native else "distributed",
                        False,
                    )
                    out.writerow([i, rep, order, mode, cpu, *result])
                    f.flush()
                    print(i, rep, mode, result[1:], flush=True)
                    assert result[-1], dest
                    if not native:
                        assert products(dest) == expected, dest
                    else:
                        (deck,) = (dest / "runs").glob("*.run")
                        assert (
                            deck.parent / deck.read_text().splitlines()[5].strip()
                        ).stat().st_size > 0


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    mode = sys.argv[2]
    if mode == "time":
        series(root, sys.argv[3])
    else:
        ids = list(map(int, sys.argv[3:])) or [1143, 485, 1, 925, 1641, 1617, 1660, 459]
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda i: run(root, mode, i), ids))
