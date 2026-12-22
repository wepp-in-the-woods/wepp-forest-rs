"""Reproduce the paired contrasts and refinement ranges from saved tables."""

import itertools
import sys
from pathlib import Path

from check import key
from matrix import BLENDS, HERE, LAWS, read


def report(d):
    signals = {key(r): r for r in read(d / "samples.csv")}
    runs = {
        key(r): {**signals[key(r)], **r}
        for r in read(d / "runs.csv")
        if r["blend"] in BLENDS and "0" not in key(r)[3:5]
    }

    def v(k, f):
        return float(runs[k][f])

    def bulk(k):
        return (*k[:2], "bulk", *k[3:])

    pairs = [k for k in runs if k[2] != "bulk"]
    assert len(pairs) == 1296
    for f, g in [
        ("early_share", "early_share"),
        ("fixed", "fixed"),
        ("pooled", "pooled"),
        ("lower", "upper"),
        ("lower32", "upper32"),
        ("untagged", "untagged"),
    ]:
        diffs = [(100 * (v(k, f) - v(bulk(k), g)), k) for k in pairs]
        print(
            f,
            "nonpositive",
            sum(x <= 0 for x, k in diffs),
            "min pp",
            min(diffs),
            "reserved min",
            min(x for x, k in diffs if k[1] == "middle"),
        )
    print(
        "Max tagged export difference, updated and bulk (kg)",
        max(
            abs(v(k, "tag_kg") - v(bulk(k), "tag_kg"))
            for k in pairs
            if k[2] == "update"
        ),
    )
    for field in ("tag_kg", "peak_g_l", "early_share"):
        print(
            "Largest feed-order gap",
            field,
            max(
                (abs(v(k, field) - v((k[0], "late", *k[2:]), field)), k)
                for k in runs
                if k[1] == "early"
            ),
        )
    for blend, law in itertools.product(BLENDS, LAWS):
        ks = [k for k in runs if k[0] == blend and k[2] == law]
        assert len(ks) == 216
        values = [100 * v(k, "early_share") for k in ks]
        print(blend, law, "range (%)", min(values), max(values))
        for axis, a, b in [
            ("space", (128, 512), (256, 512)),
            ("time", (128, 512), (128, 1024)),
            ("whole strip", (256, 256), (512, 512)),
        ]:
            print(
                axis,
                "max gap pp",
                max(
                    100
                    * abs(
                        v(k, "early_share") - v((*k[:5], *map(str, b)), "early_share")
                    )
                    for k in ks
                    if k[5:] == tuple(map(str, a))
                ),
            )
    for f in ("pooled", "pooled32"):
        print(
            f,
            "max deviation pp",
            max(abs(v(k, f) - v(k, "early_share")) * 100 for k in pairs),
        )


if __name__ == "__main__":
    report(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
