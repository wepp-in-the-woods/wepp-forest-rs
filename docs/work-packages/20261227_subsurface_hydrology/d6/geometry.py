"""Preserve source profiles and integrate each clipped linear slope segment."""

import csv
import itertools
import sys
from fractions import Fraction as F
from pathlib import Path

from panel import ARCHIVE, hills


def split(length, grade, dx=1):
    n = max(1, round(length / dx))
    step = length / n
    pairs = list(map(F, grade.replace(",", " ").split()))
    points = list(zip(pairs[::2], pairs[1::2], strict=True))
    assert points[0][0] == 0 and points[-1][0] == 1
    assert all(l[0] < r[0] for l, r in itertools.pairwise(points))

    def at(x):
        for (x0, a), (x1, b) in itertools.pairwise(points):
            if x <= x1:
                return a + (x - x0) * (b - a) / (x1 - x0)
        raise ValueError(x)

    def mean(rows):
        return sum((y - x) * (a + b) / 2 for (x, a), (y, b) in itertools.pairwise(rows))

    check = F(0)
    for j in range(n):
        lo, hi = F(j, n), F(j + 1, n)
        knots = [
            (lo, at(lo)),
            *((x, g) for x, g in points if lo < x < hi),
            (hi, at(hi)),
        ]
        cells = [((x - lo) * n, g) for x, g in knots]
        check += mean(cells) / n
        yield (
            step,
            mean(cells),
            f"{len(cells)} {float(step):.17g}\n"
            + " ".join(f"{float(x):.17g}, {float(g):.17g}" for x, g in cells),
        )
    assert check == mean(points)


def expand(src, runs, h, dx=1):
    stem = f"p{h}"

    def read(ext):
        return (src / f"{stem}.{ext}").read_text()

    def write(ext, s):
        (runs / f"{stem}.{ext}").write_text(s)

    slope = read("slp").splitlines()
    n = int(slope[1])
    assert len(slope) == 3 + 2 * n
    profiles = []
    parents = []
    geometry = []
    for j, (label, grade) in enumerate(zip(slope[3::2], slope[4::2], strict=True)):
        length = F(label.split()[1])
        for step, g, profile in split(length, grade, dx):
            profiles.append(profile)
            parents.append(j)
            geometry.append((j + 1, float(step), float(g)))
    size = len(parents)
    write("slp", "\n".join([slope[0], str(size), slope[2], *profiles]) + "\n")
    head, body = read("sol").split("Any comments:\n")
    rows = body.strip().splitlines()
    assert rows.pop(0).split() == [str(n), "1"]
    soils = []
    for _ in range(n):
        count = int(rows[0].split("'")[4].split()[0]) + 2
        soils.append("\n".join(rows[:count]) + "\n")
        del rows[:count]
    assert not rows
    write(
        "sol", head + f"Any comments:\n{size} 1\n" + "".join(soils[j] for j in parents)
    )
    marker = "used for each OFE\n"
    intro, body = read("man").split(marker)
    key = f"{n} # number of ofes"
    assert intro.count(key) == 2
    intro = intro.replace(key, f"{size} # number of ofes")
    lines = body.rstrip().splitlines()
    rotation = lines[n : n + 2]
    years = int(rotation[1].split()[0])
    assert len(lines) == n + 2 + years * n * 2
    output = [lines[j] for j in parents] + rotation
    for year in range(years):
        for index, j in enumerate(parents, 1):
            k = n + 2 + 2 * (year * n + j)
            name = f"OFE: {j + 1}>"
            assert name in lines[k] and int(lines[k].split()[0]) == 1
            output.extend([lines[k].replace(name, f"OFE: {index}>"), lines[k + 1]])
    write("man", intro + marker + "\n".join(output) + "\n")
    return geometry


def stage(w):
    with (w / "grid.csv").open("x") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["basin", "hill", "cell", "ofe", "dx", "grade"])
        for b, h, *_ in hills():
            for mode in "DS":
                src = ARCHIVE / b / f"{mode}-room/runs"
                root = w / "decks" / b / str(h) / mode
                root.mkdir(parents=True)
                for name in [f"p{h}.{ext}" for ext in ["cli", "run.toml"]] + [
                    "pmetpara.txt",
                    "frost.txt",
                    "gwcoeff.txt",
                ]:
                    (root / name).symlink_to(src / name)
                if mode == "D":
                    rows = expand(src, root, h)
                    for i, r in enumerate(rows, 1):
                        out.writerow([b, h, i, *r])
                else:
                    for ext in ["man", "slp", "sol"]:
                        name = f"p{h}.{ext}"
                        (root / name).symlink_to(root.parent / "D" / name)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
