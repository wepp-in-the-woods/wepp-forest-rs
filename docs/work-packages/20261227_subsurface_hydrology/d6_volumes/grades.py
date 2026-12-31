"""Integrate each piecewise-linear source profile over equal sublengths."""

import itertools
import math


def grades(path, count):
    data = path.read_text().replace(",", " ").split()
    assert data[0] == "97.5" and data[1] == "1"
    values = list(map(float, data[6:]))
    points = list(zip(values[::2], values[1::2], strict=True))
    assert len(points) == int(data[4]) and points[0][0] == 0 and points[-1][0] == 1
    assert all(y > 0 for _, y in points)

    def mean(a, b):
        total = 0.0
        for (x0, y0), (x1, y1) in itertools.pairwise(points):
            assert x0 < x1
            low, high = max(x0, a), min(x1, b)
            if low < high:
                center = (low + high) / 2
                total += (high - low) * (y0 + (y1 - y0) * (center - x0) / (x1 - x0))
        return total / (b - a)

    full = mean(0, 1)
    local = [mean(i / count, (i + 1) / count) for i in range(count)]
    assert math.isclose(sum(local) / count, full, rel_tol=1e-14)

    def project(s):
        return s / math.hypot(1, s)

    return full, local, [project(s) / project(full) for s in local]
