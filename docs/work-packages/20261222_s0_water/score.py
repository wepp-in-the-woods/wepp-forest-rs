"""Score all four pairs per hill. Only round zero is warm-up."""

import csv
import sys
from pathlib import Path
from statistics import median

from replay import IDS, timing
from scores import read


def save(p, rows):
    with p.open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def score(root):
    raw = read(root / "water/raw.csv")
    assert len(raw) == 64 and {r["cpu"] for r in raw} == {"6"}
    assert len(read(root / "verified.csv")) == 8
    assert len(read(root / "budgets.csv")) == 3728
    assert all(r["exit"] == "0" and r["complete"] == "True" for r in raw)
    assert [(int(r["id"]), int(r["rep"]), r["mode"]) for r in raw] == [
        (i, rep, mode)
        for i in IDS
        for rep in range(4)
        for mode in (("native", "water") if rep % 2 else ("water", "native"))
    ]
    binaries = {
        "native": timing.digest(root / "native"),
        "water": timing.digest(root / "water/model"),
    }
    assert (
        binaries["native"]
        == "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7"
    )
    data = {}
    for r in raw:
        i, j, k = int(r["id"]), int(r["rep"]), r["mode"]
        assert int(r["order"]) == int((j % 2 == 1) == (k == "water"))
        assert r["sha256"] == binaries[k]
        data[i, j, k] = float(r["wall_s"])
    rows = []
    for i in IDS:
        water, native = (
            [data[i, j, k] for j in range(1, 4)] for k in ("water", "native")
        )
        ratios = [a / b for a, b in zip(water, native)]
        rows.append(
            {
                "id": i,
                "native_s": median(native),
                "water_s": median(water),
                "min_s": min(water),
                "max_s": max(water),
                "paired": median(ratios),
                "min_pair": min(ratios),
                "worst_pair": max(ratios),
                "pooled": sum(water) / sum(native),
                "budget2_s": 2 * median(native),
                "budget4_s": 4 * median(native),
                "excess4_s": max(0, median(water) - 4 * median(native)),
                "pass4": int(median(ratios) <= 4),
            }
        )
    save(root / "scores.csv", rows)
    groups = []
    for label, ids in [("development", timing.DEVELOPMENT), ("all", IDS)]:
        selected = [r for r in rows if r["id"] in ids]
        w, n = [
            sum(data[i, j, k] for i in ids for j in range(1, 4))
            for k in ("water", "native")
        ]
        groups.append(
            {
                "group": label,
                "median": median(r["paired"] for r in selected),
                "p95": max(r["paired"] for r in selected),
                "worst": max(r["worst_pair"] for r in selected),
                "water_s": w,
                "native_s": n,
                "pooled": w / n,
            }
        )
    save(root / "groups.csv", groups)
    print(groups)
    print(
        "PASS" if groups[0]["median"] <= 2 and all(r["pass4"] for r in rows) else "HOLD"
    )


if __name__ == "__main__":
    score(Path(sys.argv[1]).resolve())
