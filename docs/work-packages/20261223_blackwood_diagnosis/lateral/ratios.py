"""Change only the 10:1 horizontal/vertical conductivity horizons on copied 7778 soils."""

import argparse
import re
import shutil
from collections import Counter
from pathlib import Path


def edit(source, target, ratio):
    lines = source.read_bytes().splitlines(keepends=True)
    assert lines[0].strip() == b"7778"
    counts = Counter()
    for i, line in enumerate(lines):
        fields = list(re.finditer(rb"\S+", line.split(b"#")[0]))
        if len(fields) != 11 or not fields[0][0][:1].isdigit():
            continue
        token = fields[3]
        old = float(token[0])
        assert old in [1.0, 10.0]
        counts[old] += 1
        if old == 10.0:
            lines[i] = (
                line[: token.start()] + str(float(ratio)).encode() + line[token.end() :]
            )
    assert counts
    target.write_bytes(b"".join(lines))
    return counts


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cal", type=Path)
    ap.add_argument("work", type=Path)
    ap.add_argument("ratio", type=int)
    a = ap.parse_args()
    base = a.cal / "final/p100_t0"
    case = a.work / f"K{a.ratio}"
    root = case / "base"
    shutil.copytree(base / "runs", root / "runs")
    shutil.copy(base / "status", root / "status")
    (case / "full").mkdir()
    shutil.copy(a.cal / "spring/full/model", case / "full/model")
    counts = Counter()
    for h in range(1, 602):
        soil = Path(f"runs/p{h}.sol")
        counts.update(edit(base / soil, root / soil, a.ratio))
    assert counts == {1.0: 3085, 10.0: 6901}
    print(counts)
