"""Instrumented check, clean check, and one-CPU serial comparison."""

import csv
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from couple import base

# isort: split
from scores import products

timing = base.timing
IDS = (*timing.DEVELOPMENT, *timing.CHALLENGE)
NATIVE = "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7"


def verify(root, mode):
    def run(i):
        dest = root / mode / "check" / str(i)
        result = timing.run(root / mode, dest, i, "distributed", True)
        print(i, result, flush=True)
        if not result[-1]:
            print((dest / "log").read_text()[-820:], flush=True)
        assert result[-1], dest

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(run, base.IDS))


def series(root):
    (cpu,) = os.sched_getaffinity(0)
    assert timing.digest(root / "native") == NATIVE
    with (root / "raw.csv").open("x") as f:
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
            assert expected and expected == products(root / "clean/check" / str(i))
            for rep in range(4):
                for order, mode in enumerate(
                    ("native", "coupled") if rep % 2 else ("coupled", "native")
                ):
                    dest = root / "runs" / str(i) / str(rep) / mode
                    native = mode == "native"
                    result = timing.run(
                        root if native else root / "clean",
                        dest,
                        i,
                        "native" if native else "distributed",
                        True,
                    )
                    out.writerow([i, rep, order, mode, cpu, *result])
                    f.flush()
                    print(i, rep, mode, result[1:], flush=True)
                    assert result[-1], dest
                    if native:
                        (deck,) = (dest / "runs").glob("*.run")
                        assert (
                            deck.parent / deck.read_text().splitlines()[5].strip()
                        ).stat().st_size > 0
                    else:
                        assert products(dest) == expected, dest


def chemistry(root):
    (cpu,) = os.sched_getaffinity(0)
    with (root / "p11.csv").open("x") as f:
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
        for i in (1617, 1660):
            full = products(root / "clean/check" / str(i))
            for rep in range(4):
                for order, quality in enumerate(
                    (True, False) if rep % 2 else (False, True)
                ):
                    mode = "full" if quality else "mineral"
                    dest = root / "p11" / str(i) / str(rep) / mode
                    result = timing.run(root / "clean", dest, i, "distributed", quality)
                    out.writerow([i, rep, order, mode, cpu, *result])
                    f.flush()
                    assert result[-1], dest
                    expected = (
                        full
                        if quality
                        else {
                            k: v
                            for k, v in full.items()
                            if k
                            not in ("budget.csv", "out/interchange/H.wq.daily.parquet")
                        }
                    )
                    got = products(dest)
                    assert got == expected, (
                        dest,
                        got.keys() ^ expected.keys(),
                        [k for k in got if got[k] != expected.get(k)],
                    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "time":
        series(root)
    elif sys.argv[2] == "chemistry":
        chemistry(root)
    else:
        assert sys.argv[2] in ("clean", "probe")
        verify(root, sys.argv[2])
