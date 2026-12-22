"""Verify release products and reduce the prespecified A05 groups."""

import csv
import sys
from pathlib import Path
from statistics import median

from timing import CASES, CHALLENGE, DEVELOPMENT, HERE, MODES, digest

BASE = HERE.parent / "20261221_hydrology_architecture"
REFERENCE = HERE.parent / "20261222_controls"


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def products(path):
    return {
        str(f.relative_to(path)): digest(f)
        for f in [*path.glob("out/**/*"), path / "budget.csv"]
        if f.is_file()
    }


def check(root, raw):
    refs = read(REFERENCE / "products.csv")
    seen = {}
    binaries = {"native": digest(root / "native"), "model": digest(root / "model")}
    for r in raw:
        group, idx, mode = r["series"], r["id"], r["mode"]
        assert r["complete"] == "True" and r["exit"] == "0"
        assert r["sha256"] == binaries["native" if mode == "native" else "model"]
        path = root / group / idx / r["rep"] / mode
        if mode == "native":
            (deck,) = (path / "runs").glob("*.run")
            requested = deck.read_text().splitlines()[5].strip()
            assert (deck.parent / requested).stat().st_size > 0
            continue
        files = products(path)
        key = group, idx, mode
        assert files and seen.setdefault(key, files) == files, path
        if mode == "distributed" and group != "common":
            assert files == {v["path"]: v["sha256"] for v in refs if v["id"] == idx}, (
                path
            )
    assert len({r["cpu"] for r in raw}) == 1


def score(root):
    raw = read(root / "raw.csv")
    check(root, raw)
    obs = {
        (r["series"], int(r["id"]), int(r["rep"]), r["mode"]): float(r["wall_s"])
        for r in raw
    }
    groups = {"full": DEVELOPMENT, "common": (1617, 1660), "challenge": CHALLENGE}
    assert len(obs) == len(raw)
    assert set(obs) == {
        (group, i, r, m)
        for group, ids in groups.items()
        for i in ids
        for r in ([1] if group == "challenge" else range(4))
        for m in MODES
    }
    with (root / "scores.csv").open("w") as f, (root / "groups.csv").open("w") as g:
        out = csv.writer(f, lineterminator="\n")
        summary = csv.writer(g, lineterminator="\n")
        out.writerow(
            [
                "series",
                "id",
                "reps",
                "native_s",
                "standard_s",
                "distributed_s",
                "min_s",
                "max_s",
                "vs_native",
                "vs_standard",
                "historical_stage1_over_current",
                "worst_native_pair",
                "pooled_native",
                "over4",
            ]
        )
        summary.writerow(
            [
                "series",
                "median_native",
                "p95_native",
                "worst_native_pair",
                "pooled_native",
                "median_standard",
                "median_stage1_over_current",
            ]
        )
        for group, ids in groups.items():
            challenge = group == "challenge"
            reps = [1] if challenge else [1, 2, 3]
            past = read(BASE / ("common.csv" if group == "common" else "base.csv"))
            ratios, standards, speedups, all_pairs = [], [], [], []
            for i in ids:
                native, standard, dist = [
                    [obs[group, i, r, m] for r in reps] for m in MODES
                ]
                trial = (
                    [float(CASES[i]["stage1_trial_s"])]
                    if challenge
                    else [
                        float(r["wall_s"])
                        for r in past
                        if r["mode"] == "trial"
                        and int(r["id"]) == i
                        and int(r["rep"]) in reps
                    ]
                )
                pairs = [x / y for x, y in zip(dist, native, strict=True)]
                ratios.append(median(pairs))
                standards.append(
                    median(x / y for x, y in zip(dist, standard, strict=True))
                )
                speedups.append(median(x / y for x, y in zip(trial, dist, strict=True)))
                all_pairs.extend(zip(dist, native, strict=True))
                out.writerow(
                    [
                        group,
                        i,
                        len(reps),
                        median(native),
                        median(standard),
                        median(dist),
                        min(dist),
                        max(dist),
                        ratios[-1],
                        standards[-1],
                        speedups[-1],
                        max(pairs),
                        sum(dist) / sum(native),
                        int(ratios[-1] > 4),
                    ]
                )
            if not challenge:
                x, y = zip(*all_pairs)
                summary.writerow(
                    [
                        group,
                        median(ratios),
                        max(ratios),
                        max(a / b for a, b in all_pairs),
                        sum(x) / sum(y),
                        median(standards),
                        median(speedups),
                    ]
                )


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Enable assertions")
    score(Path(sys.argv[1]))
