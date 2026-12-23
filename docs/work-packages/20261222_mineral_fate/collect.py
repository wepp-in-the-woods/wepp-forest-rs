"""Compare native-clock cumulative histories and retain compact evidence."""

import csv
import sys
from itertools import pairwise
from pathlib import Path

from sweep import GRIDS, LOCAL, OLD, RULES, local_check, matrix, read


def comparisons():
    for er in ("on", "off"):

        def case(n, c, er=er):
            return (1641, "pond", "short", n, c, er, "plane")

        for a, b in pairwise(GRIDS):
            yield "joint", case(a, 0.375), case(b, 0.375)
            yield "space", case(a, 0.375 * a / 512), case(b, 0.375 * b / 512)
        for n in (32, 128, 256):
            clocks = sorted(
                [
                    r[4]
                    for r in matrix()
                    if r[:4] == (1641, "pond", "short", n) and r[5] == er
                ],
                reverse=True,
            )
            for a, b in pairwise(clocks):
                yield "time", case(n, a), case(n, b)


def compare(dest, paths):
    # Aligned clocks here are nested. Between transfers each cumulative
    # amount is constant. Integrate the absolute gap on the finer grid.
    def data(key):
        with (paths[key] / "series.csv").open() as f:
            next(f)
            return [list(map(float, row)) for row in csv.reader(f)]

    with (dest / "refinement.csv").open("w") as f:
        print(
            "axis,erosion,n,c,next_n,next_c,rule,quantity,max_gap_kg,at_s,mean_gap_kg,end_delta_kg",
            file=f,
        )
        for axis, a, b in comparisons():
            coarse, fine = data(a), data(b)
            stride = len(fine) // len(coarse)
            assert len(fine) == stride * len(coarse)
            assert all(
                x[0] == y[0]
                for x, y in zip(coarse, fine[stride - 1 :: stride], strict=True)
            )
            for j, rule in enumerate(RULES):
                for col, what in [(2 * j + 1, "out"), (2 * j + 2, "dep")]:
                    worst = when = area = old = t = 0.0
                    for i, row in enumerate(fine, 1):
                        area += old * (row[0] - t)
                        t = row[0]
                        prev = coarse[i // stride - 1][col] if i >= stride else 0.0
                        old = abs(row[col] - prev)
                        if old > worst:
                            worst, when = old, t
                    print(
                        axis,
                        a[5],
                        a[3],
                        a[4],
                        b[3],
                        b[4],
                        rule,
                        what,
                        worst,
                        when,
                        area / t,
                        fine[-1][col] - coarse[-1][col],
                        sep=",",
                        file=f,
                    )


def collect(root):
    paths = {r: root / "-".join(map(str, r)) for r in (LOCAL, *matrix())}
    local_check(paths[LOCAL])
    dest = root / "results"
    dest.mkdir(exist_ok=True)
    ref = {
        (r["id"], r["loss"], r["sequence"], r["n"], r["c"], r["phase"]): r
        for r in read(OLD / "events.csv")
        if r["panels"] == "1"
    }
    same = 0
    water = {}
    with (dest / "water.csv").open("w") as f:
        keys = [
            "id",
            "loss",
            "sequence",
            "n",
            "c",
            "phase",
            "end_s",
            "steps",
            "water_in_m3",
            "entry_m3",
            "retained_m3",
            "mobile_m3",
            "out_m3",
            "reinf_m3",
            "capture_m3",
            "water_error",
        ]
        print(*keys, sep=",", file=f)
        for config, path in paths.items():
            for r in read(path / "events.csv"):
                k = tuple(r[x] for x in keys[:6])
                if k in ref:
                    assert all(r[field] == ref[k][field] for field in keys)
                    if config[5] == "on":
                        assert r == ref[k]
                        same += 1
                vals = [r[x] for x in keys]
                if k in water:
                    assert water[k] == vals
                else:
                    water[k] = vals
                    print(*vals, sep=",", file=f)
    print(same, "phase matches with published passive events including local replays")
    for name in ("local", "balance", "history", "results", "peaks"):
        with (dest / (name + ".csv")).open("w") as f:
            for config, path in paths.items():
                with (path / (name + ".csv")).open() as src:
                    header = next(src)
                    if config == LOCAL:
                        f.write(header)
                    f.writelines(src)
    with (dest / "paired.csv").open("w") as f:
        print(
            "id,loss,sequence,n,c,erosion,rule,steps,max_out_gap_kg,max_dep_gap_kg",
            file=f,
        )
        for config, path in paths.items():
            if config == LOCAL:
                continue
            with (path / "series.csv").open() as fp:
                next(fp)
                s = [list(map(float, row)) for row in csv.reader(fp)]
            for j, rule in enumerate(RULES):
                if rule == "Retain":
                    continue
                gaps = [max(abs(r[k + 2 * j] - r[k + 2]) for r in s) for k in (1, 2)]
                print(*config[:6], rule, len(s), *gaps, sep=",", file=f)
    compare(dest, paths)


if __name__ == "__main__":
    collect(Path(sys.argv[1]))
