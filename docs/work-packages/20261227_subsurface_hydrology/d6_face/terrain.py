"""Reintegrate the archived slope knots over each nested subcell."""

import csv
import itertools
import math
import sys
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d6"))

from geometry import split

w = Path(sys.argv[1])
with (w / "grid.csv").open() as f:
    rows = list(csv.DictReader(f))
with (w / "terrain.csv").open("w") as f:
    out = csv.writer(f, lineterminator="\n")
    for b, h in sorted({(r["basin"], r["hill"]) for r in rows}):
        lines = (w / "decks" / b / h / "D" / f"p{h}.slp").read_text().splitlines()[4::2]
        grid = [r for r in rows if (r["basin"], r["hill"]) == (b, h)]
        for r, line in zip(grid, lines, strict=True):

            def project(x):
                return math.sin(math.atan(float(x)))

            pairs = list(map(F, line.replace(",", " ").split()))
            knots = list(zip(pairs[::2], pairs[1::2]))
            augmented = []
            for (a, g), (b1, g1) in itertools.pairwise(knots):
                augmented.extend([a, g, (a + b1) / 2, (g + g1) / 2])
            augmented.extend(knots[-1])

            def means(source, n):
                return [v for _, v, _ in split(F(n), source)]

            g = means(line, 1)[0]
            assert abs(float(g) - float(r["grade"])) <= 4 * math.ulp(float(r["grade"]))
            scales = []
            for n in [2, 4]:
                sub = means(line, n)
                assert sub == means(" ".join(map(str, augmented)), n)
                assert sum(sub) == n * g
                scales.extend(project(x) / project(g) for x in sub)
            out.writerow([b, h, *scales])
