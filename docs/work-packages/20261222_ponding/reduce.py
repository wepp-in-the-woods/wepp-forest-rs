"""Validate the step census, full reports and paired times from measure.py."""

import csv
from collections import Counter
from statistics import median

from measure import EXPECTED, REFERENCE, ROOT, products, read
from timing import digest


def state(folder):
    assert products(folder) == EXPECTED
    return [
        line
        for line in (folder / "log").read_text().splitlines()
        if line.startswith(("balance=", "hill="))
    ]


def count(folder):
    (ref,) = (r for r in read(REFERENCE / "steps.csv") if r["id"] == "1")
    cells = int(ref["cells"])
    steps = []
    histogram = Counter()
    for line in (folder / "log").read_text().splitlines():
        if line.startswith("STEP "):
            assert int(line.split()[1]) == cells
            steps.append([0, 0])
        if line.startswith("SOLVE "):
            _, limit, *data = line.split()
            expand, bisect, n, adj, prev, anywhere = map(int, data)
            assert limit in ("capacity", "room", "supply", "tie")
            assert 0 <= adj <= prev <= anywhere <= n
            steps[-1][0] += n
            steps[-1][1] += n - anywhere
            for j, v in enumerate((n, adj, prev, anywhere)):
                histogram[limit, expand, bisect, j] += v
    assert len(steps) == int(ref["steps"])
    assert all(0 <= unique <= calls <= cells for calls, unique in steps)
    with (ROOT / "solves.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "limit",
                "expansions",
                "bisections",
                "solves",
                "adjacent",
                "previous",
                "any_in_step",
            ]
        )
        for key in sorted({k[:3] for k in histogram}):
            out.writerow([*key, *(histogram[*key, j] for j in range(4))])
    with (ROOT / "steps.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["cells", "solves", "distinct", "steps"])
        for (calls, unique), n in sorted(Counter(map(tuple, steps)).items()):
            out.writerow([cells, calls, unique, n])


def main():
    runs = ROOT / "runs"
    count(runs / "observe" / "count")
    ref = state(runs / "0" / "base")
    for variant in ("count", "shadow"):
        assert ref and state(runs / "observe" / variant) == ref
    rows = read(ROOT / "timing.csv")
    assert len(rows) == 20 and len({r["cpu"] for r in rows}) == 1
    wall = {}
    for r in rows:
        rep, build = int(r["rep"]), r["build"]
        assert r["complete"] == "True" and r["exit"] == "0"
        binary = {"native": "base/native", "standard": "base/model"}.get(
            build, build + "/model"
        )
        assert r["sha256"] == digest(ROOT / binary)
        if build in ("base", "last"):
            assert state(runs / str(rep) / build) == ref
        wall[rep, build] = float(r["wall_s"])
    past = read(REFERENCE.parent / "20261221_hydrology_architecture" / "base.csv")
    stage1 = median(
        float(r["wall_s"])
        for r in past
        if r["id"] == "1" and r["mode"] == "trial" and r["rep"] != "0"
    )
    reps = range(1, 5)
    for build in ("native", "standard", "base", "last"):
        times = [wall[i, build] for i in reps]
        print(build, "median, min, max", median(times), min(times), max(times))
        if build in ("base", "last"):
            ratios = [wall[i, build] / wall[i, "native"] for i in reps]
            print(
                "native median, worst, pooled",
                median(ratios),
                max(ratios),
                sum(times) / sum(wall[i, "native"] for i in reps),
            )
            print(
                "standard median",
                median(wall[i, build] / wall[i, "standard"] for i in reps),
                "Stage 1 median / median",
                stage1 / median(times),
            )
    savings = [1 - wall[i, "last"] / wall[i, "base"] for i in reps]
    print("paired reduction", savings, "median", median(savings))


if __name__ == "__main__":
    main()
