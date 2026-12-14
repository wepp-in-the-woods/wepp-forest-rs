#!/usr/bin/env bash
# From the Rust root, pass a new scratch directory and a Forest clone.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?new scratch directory}")
forest=$(realpath "${2:?Forest clone}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
git -C "$forest" archive 77f6f327fbb3081ab3685af17b7a20b7802a8287 src fpm-src | tar -xC "$work"
mkdir "$work/rust"
git archive b50c0cae7e9fe511975009f942a9611f93b1bb61 Cargo.toml Cargo.lock src examples third_party |
    tar -xC "$work/rust"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../clean
    patch --fuzz=0 -p2 <"$pkg/bottom_freeze.diff"
    make -j12 wepp_hill
    cd ../rust
    CARGO_TARGET_DIR="$work/target" cargo build --release --locked --bin wepp-forest-rs
) >"$work/build.log" 2>&1

for i in 133 138; do
    deck=cloud/fr/fractious-injustice/wepp/runs/p$i.run
    for lane in clean orig first late rust; do
        folder="$work/$i/$lane"
        python3 -B tools/stage_hillslope.py "$deck" "$folder"
        (
            cd "$folder/runs"
            case "$lane" in
                clean) "$work/clean" <"p$i.run" >../log; exit ;;
                rust) "$work/target/release/wepp-forest-rs" run "p$i.run" >../daily.csv; exit ;;
                first) echo '1986 39 5 0.050' >lookup ;;
                late)
                    if [[ $i == 133 ]]; then
                        echo '1986 344 4 0.050' >lookup
                    else
                        echo '2014 316 24 0.060' >lookup
                    fi ;;
            esac
            "$work/src/wepp_hill" <"p$i.run" >../log
        )
    done
    for field in wat element; do
        cmp "$work/$i/clean/output/H$i.$field.dat" "$work/$i/orig/output/H$i.$field.dat"
    done
done

python3 - "$work" <<'PY'
import csv
from decimal import Decimal
from pathlib import Path
import sys

def records(lane):
    for line in (root / lane / "log").read_text().splitlines():
        row = line.split()
        if row and row[0] in ("FACE", "NEED", "STEP"):
            yield row[0], tuple(map(int, row[1:4])), tuple(map(int, row[4:6])), list(map(float, row[6:]))

def water(lane):
    wat = root / lane / "output" / f"H{i}.wat.dat"
    return {(int(v[2]), int(v[1])): Decimal(v[5]) for v in map(str.split, wat.read_text().splitlines())
            if v and v[0] == "1"}

for i, count, later in [(133, 329, (1986, 344, 4)), (138, 311, (2014, 316, 24))]:
    root = Path(sys.argv[1]) / str(i)
    parent = list(records("orig"))
    starts = [k for tag, k, _, _ in parent if tag == "FACE"]
    assert len(starts) == count and starts[0] == (1986, 39, 5)
    print(i, count, "starts in a full cell")
    for lane, date in [("first", starts[0]), ("late", later)]:
        before = [(tag, cell, vals) for tag, k, cell, vals in parent if k == date]
        after = [(tag, cell, vals) for tag, k, cell, vals in records(lane) if k == date]
        assert [x[0] for x in before] == ["FACE", "NEED", "STEP", "NEED", "STEP"]
        assert [x[0] for x in after] == ["FACE", "NEED", "STEP"]
        assert before[0] == after[0]
        assert before[1][2][:3] == [0., 0., 0.] and before[1][2][4] == 0.
        assert before[2][2][:2] == [1., 0.]
        assert before[3][1] == after[1][1]
        assert before[3][2][1:] == after[1][2][1:]
        assert before[4][2][0] == 3599. and after[2][2][0] == 3600.
        assert after[2][2][1] > before[4][2][1]
        print(date, "parent", before, "control", after)
    with (root / "rust/daily.csv").open() as stream:
        rust = {(1985 + int(row["simulation_year"]), int(row["julian_day"])): Decimal(row["runoff_mm"])
                for row in csv.DictReader(stream)}
    original = water("orig")
    assert len(original) == 14245 and rust.keys() == original.keys()
    print(i, "Rust Q sum (mm)", sum(rust.values()))
    for lane in ("orig", "first", "late"):
        q = water(lane)
        assert q.keys() == original.keys()
        print(lane, "Q sum (mm)", sum(q.values()))
        for model, comparison in [("parent", original), ("Rust", rust)]:
            print("max gap vs", model, max((abs(q[k] - comparison[k]), k, q[k], comparison[k]) for k in q))
PY
