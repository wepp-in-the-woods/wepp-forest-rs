#!/usr/bin/env bash
# Run from the Rust root. Change one LOCATE argument per control replay.
set -euo pipefail
pkg=$(cd "$(dirname "$0")" && pwd)
work=$(realpath -m "${1:?provide a fresh directory}")
forest=$(realpath "${2:?provide a Forest clone}")
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
mkdir "$work"
git -C "$forest" archive a18d67db0b561fe61ea03df2c2393e4594fc100f src fpm-src | tar -xC "$work"
(
    cd "$work/src"
    make clean
    make -j8 wepp
    make -j8 wepp_hill
    cp wepp_hill ../parent
    patch --fuzz=0 -p2 <"$pkg/grand_lake.diff"
    make -j8 wepp_hill
    make prepare_watershed_includes
) >"$work/build.log" 2>&1

for lane in parent observed face100 face110; do
    python3 -B tools/stage_hillslope.py forest2006/low-sev-fire-sandy-loam/p23.run "$work/$lane-deck"
    (
        cd "$work/$lane-deck/runs"
        exe="$work/src/wepp_hill"
        case "$lane" in
            parent) exe="$work/parent" ;;
            face*) touch "$lane" ;;
        esac
        "$exe" <p23.run >../trace
    )
done
for field in wat element; do
    cmp "$work/parent-deck/output/H23.$field.dat" "$work/observed-deck/output/H23.$field.dat"
done

python3 - "$work" <<'PY'
from decimal import Decimal
from pathlib import Path
import sys


def read(lane):
    blocks = {}
    full = []
    for line in (Path(sys.argv[1]) / (lane + "-deck/trace")).read_text().splitlines():
        row = line.split()
        if not row:
            continue
        if row[0] == "FULL":
            full.append(row[1:])
        if row[0] == "FRONT":
            block = blocks[int(row[1])] = []
        if row[0] in ("FRONT", "IN", "STEP", "REFREEZE", "OUT"):
            block.append(row)
    return blocks, full


base, full = read("observed")
assert full[0][:3] == ["2020", "346", "24"]
print(len(full), "starts in a fully frozen cell")
for year, depth in [(2020, 100), (2021, 110)]:
    a = base[year]
    b = read("face" + str(depth))[0][year]
    # Check forcing, reconstructed depth, cell geometry and stocks at entry.
    assert a[0][:5] == b[0][:5] and a[0][8:] == b[0][8:]
    assert a[1:13] == b[1:13] and all(r[0] == "IN" for r in a[1:13])
    assert all(r[4] == "1" and r[3] == r[5] for r in a[1:1 + depth // 10])
    assert a[13][:3] == ["STEP", *a[0][6:8]]
    assert list(map(float, a[13][3:])) == [0, 0, 1, 0]
    assert b[13][:3] == ["STEP", *b[0][6:8]] and float(b[13][5]) == 3600
    if year == 2021:
        assert a[14][:3] == ["REFREEZE", "2", "2"]
        assert list(map(float, a[14][3:])) == [3599, 3599]
        assert a[-1][2] == a[12][5] and float(b[-1][2]) > float(a[-1][2])
    for block in (a, b):
        for row in block:
            if row[0] != "IN":
                print(*row)


def runoff(lane):
    path = Path(sys.argv[1]) / (lane + "-deck/output/H23.wat.dat")
    rows = [line.split() for line in path.read_text().splitlines()]
    values = {(int(r[2]), int(r[1])): Decimal(r[5]) for r in rows if r and r[0] == "1"}
    assert len(values) == 1096
    print(lane, "Q mm on 2021/85, 2021/92 and total", values[2021, 85],
          values[2021, 92], sum(values.values()))
    return values


parent = runoff("parent")
assert runoff("face100") == parent
control = runoff("face110")
assert sum(parent.values()) == Decimal("168.19546089")
assert sum(control.values()) == Decimal("154.29573370")
assert max(parent, key=lambda k: abs(parent[k] - control[k])) == (2021, 92)
PY
