"""Independent check of the actual staged inputs and reused passes."""

import sys
from pathlib import Path

import numpy as np
from campaign import SOILS


def check(root):
    original = root / "map/runs"
    names = {p.name for p in original.iterdir()}
    for key, (k, a) in SOILS.items():
        soils = root / key / "runs"
        for suffix, b in [("", 0.12), ("04", 0.04)]:
            folder = root / (key + suffix) / "runs"
            assert {p.name for p in folder.iterdir()} == names
            for name in names:
                p = folder / name
                if name == "gwcoeff.txt":
                    assert [
                        float(line.split()[0])
                        for line in p.read_text().splitlines()
                        if line.strip()
                    ] == [0, b, 0, 1]
                elif (
                    name.startswith("p")
                    and name[1:-4].isdigit()
                    and name.endswith(".sol")
                ):
                    assert (soils / name).samefile(p)
                else:
                    assert (original / name).samefile(p)
        reused, changed, footers = 0, 0, 0
        for i in range(1, 865):
            name = f"p{i}.sol"
            src = (original / name).read_text().splitlines()
            dst = (soils / name).read_text().splitlines()
            for l, r in zip(src, dst, strict=True):
                if l.startswith("1 10000.0 "):
                    assert (
                        r.startswith("1 10000.0 ")
                        and float(r.split()[2]) == float(l.split()[2]) * 4 * k
                    )
                    footers += 1
                elif l and l[0].isdigit() and len(l.split()) == 11:
                    expected = np.array(l.split(), dtype=float)
                    if expected[3] == 10:
                        expected[3] = a
                        changed += 1
                    np.testing.assert_array_equal(
                        np.array(r.split(), dtype=float), expected
                    )
                else:
                    assert l == r
            item = f"output/H{i}.hbp"
            assert (root / key / item).samefile(root / (key + "04") / item)
            if (root / key / item).is_symlink():
                reused += 1
                source = root / ("map" if key == "fast" else "half")
                assert (root / key / item).samefile(source / item)
                assert (soils / name).read_bytes() == (
                    source / "runs" / name
                ).read_bytes()
        assert footers == 1904 and changed == 4330
        print(key, footers, changed, reused)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
