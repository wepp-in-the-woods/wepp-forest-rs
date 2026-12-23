"""Reduce serial measurements. Keep diagnostics out of the scored population."""

import csv
import sys
from pathlib import Path
from statistics import median

from plan import DEVELOPMENT


def score(path, ref=None):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    assert all(r["complete"] == "True" and r["exit"] == "0" for r in rows)
    obs = {(r["mode"], int(r["id"]), int(r["rep"])): r for r in rows}
    ids = [1617, 1660] if "common" in rows[0]["series"] else DEVELOPMENT
    assert len(obs) == len(rows) == len(ids) * 4 * len({m for m, _, _ in obs})

    def samples(mode, i):
        return [float(obs[mode, i, r]["wall_s"]) for r in range(1, 4)]

    def ratio(a, b):
        return [x / y for x, y in zip(a, b, strict=True)]

    for mode in sorted({m for m, _, _ in obs} - {"native", "control"}):
        scores, all_a, all_b = [], [], []
        for i in ids:
            a, b, c = [samples(m, i) for m in (mode, "native", "control")]
            t = samples("trial", i) if ref is None else ref[i]
            pairs = ratio(a, b)
            s = median(pairs)
            scores.append(s)
            all_a.extend(a)
            all_b.extend(b)
            print(
                rows[0]["series"],
                mode,
                i,
                *(
                    f"{x:.5g}"
                    for x in (
                        median(b),
                        median(c),
                        median(a),
                        min(a),
                        max(a),
                        s,
                        median(ratio(a, c)),
                        median(ratio(t, a)),
                        max(pairs),
                    )
                ),
                max(int(obs[mode, i, r]["rss_kib"]) for r in range(1, 4)),
                s > 4,
                sep=",",
            )
        print(
            mode,
            "median, p95, worst pair, pooled",
            *(
                round(x, 4)
                for x in (
                    median(scores),
                    max(scores),
                    max(ratio(all_a, all_b)),
                    sum(all_a) / sum(all_b),
                )
            ),
            file=sys.stderr,
        )
    if ref is None:
        return {i: samples("trial", i) for i in ids}


if __name__ == "__main__":
    print(
        "series,mode,id,native_s,control_s,wall_s,min_s,max_s,native_ratio,control_ratio,trial_speedup,worst_pair,peak_kib,over4"
    )
    ref = score(Path(sys.argv[1]))
    for path in sys.argv[2:]:
        score(Path(path), ref)
