"""Map management units of the spacing study onto equal physical cells."""

import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "spacing"))
from planes import ARMS, BASINS, launch

SIDECARS = ("trial", "inflow", "study-arm")


def expand(src, dst, dx):
    """Return the share of each physical cell assigned to each input OFE. Only accepts the plane fixture layout."""
    runs = dst / "runs"
    runs.mkdir(parents=True)
    for name in SIDECARS:
        (dst / name).symlink_to(src / name)
    for path in (src / "runs").iterdir():
        if path.suffix not in {".man", ".sol", ".slp"}:
            (runs / path.name).symlink_to(path)

    def load(ext):
        return (src / "runs" / f"p1.{ext}").read_text()

    slope = load("slp").splitlines()
    n = int(slope[1])
    assert len(slope) == 3 + 2 * n and float(slope[2].split()[1]) == 160
    edges = [Fraction(0)]
    for line, grade in zip(slope[3::2], slope[4::2], strict=True):
        points, length = line.split()
        start, left, end, right = grade.split()
        assert (points, start, end) == ("2", "0.0,", "1.0,") and left == right
        assert Fraction(length) > 0
        edges.append(edges[-1] + Fraction(length))
    total, remainder = divmod(edges[-1], dx)
    assert edges[-1] == 80 and not remainder
    fractions = np.zeros((n, total))
    parents = []
    for cell in range(total):
        for j in range(n):
            overlap = min(edges[j + 1], (cell + 1) * dx) - max(edges[j], cell * dx)
            if overlap > 0:
                fractions[j, cell] = float(overlap / dx)
        parents.append(np.flatnonzero(fractions[:, cell])[0])
    cells = [line for j in parents for line in (f"2 {float(dx)}", slope[4 + 2 * j])]
    (runs / "p1.slp").write_text(
        "\n".join([slope[0], str(total), slope[2], *cells]) + "\n"
    )

    header, body = load("sol").split("Any comments:\n")
    lines = body.splitlines(keepends=True)
    assert lines.pop(0).split() == [str(n), "1"]
    soils = []
    for _ in range(n):
        size = int(lines[0].split("'")[4].split()[0]) + 2
        assert len(lines) >= size
        soils.append("".join(lines[:size]))
        del lines[:size]
    assert not lines
    (runs / "p1.sol").write_text(
        header + f"Any comments:\n{total} 1\n" + "".join(soils[j] for j in parents)
    )

    marker = "used for each OFE\n"
    pre, table = load("man").split(marker)
    key = f"{n} # number of ofes"
    assert pre.count(key) == 2
    pre = pre.replace(key, f"{total} # number of ofes")
    rows = table.splitlines()
    rotation = rows[n : n + 2]
    years = int(rotation[1].split()[0])
    assert len(rows) == n + 2 + years * n * 2

    # A reporting boundary can cut through a physical cell. A real change
    # of slope, soil or management cannot be discarded inside that cell.
    def properties(j):
        annual = [
            rows[n + 2 + 2 * (year * n + j) + k].split("#")[0].strip()
            for year in range(years)
            for k in range(2)
        ]
        return slope[4 + 2 * j], soils[j], rows[j], annual

    profiles = [properties(j) for j in range(n)]
    for j, cell in zip(*np.nonzero(fractions), strict=True):
        if profiles[j] != profiles[parents[cell]]:
            raise ValueError("Physical change inside cell")
    out = [rows[j] for j in parents] + rotation
    for year in range(years):
        for child, parent in enumerate(parents, 1):
            k = n + 2 + 2 * (year * n + parent)
            desc = rows[k]
            label = f"OFE: {parent + 1}>"
            assert label in desc and int(desc.split()[0]) == 1
            out.extend([desc.replace(label, f"OFE: {child}>"), rows[k + 1]])
    (runs / "p1.man").write_text(pre + marker + "\n".join(out) + "\n")
    return fractions


def digest(home):
    h = hashlib.sha256()
    for path in [*(home / s for s in SIDECARS), *sorted((home / "runs").iterdir())]:
        data = path.read_bytes()
        h.update(f"{path.name} {len(data)}\n".encode())
        h.update(data)
    return h.hexdigest()


def main(archive, work, roots, experimental):
    jobs = []
    for b in BASINS:
        for mode in "DS":
            for arm in ARMS:
                key = f"{mode}-{arm}"
                binary = (
                    roots if arm == "control" else experimental
                ) / "model/target/release/wepp-forest-rs"
                old = archive / b / f"{key}-40"
                for dx, n in [(1, 1), (2, 4)]:
                    if dx == 2 and arm != "room":
                        continue
                    home = work / b / f"{key}-{80 // dx}"
                    expand(archive / b / f"{key}-{n}", home, dx)
                    ref = None
                    if dx == 2:
                        assert digest(home) == digest(old)
                        ref = old / "hills/1/H1.hbp"
                    jobs.append((0, binary, home, 1, ref))
    with ThreadPoolExecutor(len(jobs)) as pool:
        list(pool.map(launch, jobs))


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
