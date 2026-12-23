#!/usr/bin/env bash
# Historical hourly H2637 and two development controls. Linux x86-64.
set -euo pipefail
cd "$(dirname "$0")/../../.."
forest=$(realpath "${1:-../wepp-forest}")
legacy=47ac4c32faeea81bb99081f955a14c38b815ef4d
archive=b03b7b644b81e961e775778fec672f6aa5e6e8e7
pin=b96bfced25b7388e930100693f5549df93375a99
fixture=docs/work-packages/20260503-wb05a-h2637-ofe19-hourly-qcap-resolution/artifacts/replays/with_wepp_ui/runs
work=$(mktemp -d)
printf 'Scratch %s\nLegacy %s\nInputs %s\nForest %s\nRust ' "$work" "$legacy" "$archive" "$pin"
git rev-parse HEAD
mkdir -p "$work"/{legacy,forest,rust}/{runs,output}
git -C "$forest" archive "$archive:$fixture" | tar -x -C "$work/legacy/runs"
for model in forest rust; do cp -r "$work/legacy/runs/." "$work/$model/runs"; done
git -C "$forest" archive "$legacy" src | tar -x -C "$work/legacy"
# Insert observations at fixed lines of the immutable comparator only.
cd "$work/legacy"
python3 - <<'PY'
from pathlib import Path
p = Path('src/watbal_hourly.for')
lines = p.read_bytes().splitlines(keepends=True)
with p.open('wb') as out:
    for n, line in enumerate(lines, 1):
        if n in (347, 378, 386, 904):
            out.write(f"""      if(year.eq.1987.and.sdate.eq.44.and.iplane.eq.19)
     1 write(*,*) 'EVENT', {n},fin*1.e3,
     1 runoff(iplane)*efflen(iplane)/slplen(iplane)*1.e3,
     1 sum(ui_SUrunf(1:ui_LFtstp))*1.e3,surdra(iplane)*1.e3
""".encode())
        if n == 382:
            out.write(b"""           if(iplane.gt.1) write(*,*) 'RESET',year,sdate,iplane
""")
        out.write(line)
PY
make -C src wepp_hill >build.log 2>&1
(cd runs && ../src/wepp_hill <p2637.run >../run.log 2>&1)
grep 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' run.log
echo 'Source line, FIN, runoff over local area, return array sum, SURDRA (mm)'
grep ' EVENT ' run.log
awk '$1=="RESET" {hits[$4]++} END {for(i=1;i<=19;i++) print i,hits[i]+0}' run.log
cd - >/dev/null
git -C "$forest" show "$pin:release/wepp_261207_hill" >"$work/forest/hill"
chmod +x "$work/forest/hill"
(cd "$work/forest/runs" && ../hill <p2637.run >../run.log 2>&1)
grep 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' "$work/forest/run.log"
cargo build --release --locked
python3 tools/convert_run.py "$work/rust/runs/p2637.run"
target/release/wepp-forest-rs run "$work/rust/runs/p2637.run.toml" >"$work/rust.csv"
cd "$work"
python3 - <<'PY'
import calendar
import csv
import math

def wat(model):
    with open(f'{model}/output/H2637.wat.dat') as stream:
        header = next(line.split() for line in stream if line.lstrip().startswith('OFE '))
        for fields in map(str.split, stream):
            if fields and fields[0].isdigit():
                row = dict(zip(header, fields, strict=True))
                yield tuple(int(row[k]) for k in ('OFE', 'Y', 'J')), row

keys = ((i, y, j) for y in range(1987, 2021)
        for j in range(1, 366 + calendar.isleap(y)) for i in range(1, 20))
outlet = {}
with open('rust.csv') as stream:
    for key, (a, old), (b, new), rust in zip(keys, wat('legacy'), wat('forest'),
                                              csv.DictReader(stream), strict=True):
        c = int(rust['ofe']), 1986 + int(rust['simulation_year']), int(rust['julian_day'])
        if not key == a == b == c:
            raise ValueError((key, a, b, c))
        if key[0] != 19:
            continue
        outlet[key] = (float(old['Q']), float(new['Q']), float(rust['runoff_mm']))
        if key == (19, 1987, 43):
            previous = float(old['Total-Soil'])
        if key == (19, 1987, 44):
            inputs = sum(float(old[k]) for k in ('RM', 'UpStrmQ', 'SubRIn'))
            outputs = sum(float(old[k]) for k in ('QOFE', 'latqcc', 'Dp', 'Ep', 'Es', 'Er', 'Tile'))
            print('Legacy local residual mm', inputs - outputs - (float(old['Total-Soil']) - previous))
            print('Local QOFE mm', old['QOFE'], new['QOFE'], rust['qofe_mm'])
print('OFE 19 cumulative-area Q mm, legacy / Forest / Rust')
print('Days', len(outlet), 'totals', *map(math.fsum, zip(*outlet.values())))
for i, j in [(0, 1), (1, 2)]:
    k = max(outlet, key=lambda k: abs(outlet[k][i] - outlet[k][j]))
    print('Largest gap', i, j, k, *outlet[k])
PY
