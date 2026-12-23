"""Paired wall scores with independent P11 cost and sampled cycle attribution."""

import sys
from collections import Counter
from pathlib import Path
from statistics import median

from consumers import IDS, products, read, save, timing
from run import NATIVE


def pairs(root, file, ids, modes):
    rows = read(root / file)
    assert len(rows) == len(ids) * 8
    clean = timing.digest(root / "clean/model")
    times = {}
    for i in ids:
        for rep in range(4):
            for order, mode in enumerate(modes if rep % 2 else modes[::-1]):
                row = rows.pop(0)
                assert [
                    row[k]
                    for k in ["id", "rep", "order", "mode", "cpu", "exit", "complete"]
                ] == [str(i), str(rep), str(order), mode, "6", "0", "True"]
                assert row["sha256"] == (NATIVE if mode == "native" else clean)
                times[i, rep, mode] = float(row["wall_s"])
    for i in ids:
        yield i, *[[times[i, j, k] for j in range(1, 4)] for k in modes]


def score(root):
    rows = []
    for i, n, c in pairs(root, "raw.csv", IDS, ("native", "coupled")):
        r = [a / b for a, b in zip(c, n)]
        rows.append(
            {
                "id": i,
                "native_s": median(n),
                "coupled_s": median(c),
                "min_s": min(c),
                "max_s": max(c),
                "paired": median(r),
                "min_pair": min(r),
                "worst_pair": max(r),
                "native_sum_s": sum(n),
                "coupled_sum_s": sum(c),
                "pooled": sum(c) / sum(n),
            }
        )
    save(root / "scores.csv", rows)
    groups = []
    for label, ids in [("development", timing.DEVELOPMENT), ("all", IDS)]:
        selected = [r for r in rows if r["id"] in ids]
        c, n = [sum(r[k] for r in selected) for k in ("coupled_sum_s", "native_sum_s")]
        groups.append(
            {
                "group": label,
                "median": median(r["paired"] for r in selected),
                "p95": max(r["paired"] for r in selected),
                "worst": max(r["worst_pair"] for r in selected),
                "coupled_s": c,
                "native_s": n,
                "pooled": c / n,
            }
        )
    save(root / "groups.csv", groups)
    rows = []
    for i, f, m in pairs(root, "p11.csv", (1617, 1660), ("full", "mineral")):
        delta = [x - y for x, y in zip(f, m)]
        rows.append(
            {
                "id": i,
                "full_s": median(f),
                "mineral_s": median(m),
                "increment_s": median(delta),
                "min_delta_s": min(delta),
                "max_delta_s": max(delta),
            }
        )
    save(root / "increments.csv", rows)


def profile(root):
    labels = {
        "::wq::": "chemistry",
        "::wave1_erod": "erod",
        "::station_trial": "other_station",
        "::timed::sweep": "other_sweep",
    }
    rows = []
    for i in ("485", "1143", "1", "1617", "1660"):
        folder = root / "clean/stacks" / i
        assert products(folder) == products(root / "clean/check" / i)
        blocks = (folder / "frames.txt").read_text().strip().split("\n\n")
        log = (folder / "log").read_text()
        assert f"({len(blocks)} samples)" in log and "lost" not in log
        counts = Counter()
        for block in blocks:
            key = next(
                (label for name, label in labels.items() if name in block), "rest"
            )
            counts[key] += int(block.splitlines()[0])
        rows.append(
            dict(
                id=i,
                samples=len(blocks),
                period=counts.total(),
                **{
                    name: 100 * counts[name] / counts.total()
                    for name in [*labels.values(), "rest"]
                },
            )
        )
    save(root / "stacks.csv", rows)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = Path(sys.argv[1])
    score(root)
    profile(root)
