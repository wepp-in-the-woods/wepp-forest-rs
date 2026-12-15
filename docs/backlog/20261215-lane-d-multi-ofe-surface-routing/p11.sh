#!/usr/bin/env bash
# Compare the existing hourly water paths. This does not enable Lane D.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
port=$(cd "$here/../../.." && pwd)
forest=${1:-"$port/../wepp-forest"}
pin=b96bfced25b7388e930100693f5549df93375a99
fixture=tests/fixtures/mofe_coefficient_ownership/default
work=$(mktemp -d)
printf 'Scratch directory %s\n' "$work"
git -C "$port" rev-parse HEAD
mkdir "$work/runs" "$work/output"
git -C "$forest" archive "$pin:$fixture" | tar -x -C "$work/runs"
git -C "$forest" show "$pin:release/wepp_261207_hill" > "$work/hill"
chmod +x "$work/hill"
(cd "$work/runs" && ../hill < p11.run > ../forest.log 2>&1)
grep 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' "$work/forest.log"
cd "$port"
cargo build --locked --release
python3 tools/convert_run.py "$work/runs/p11.run"
target/release/wepp-forest-rs run "$work/runs/p11.run.toml" > "$work/daily.csv"
cd "$work"
python3 - <<'PY'
import csv
from datetime import date, timedelta

with open('daily.csv') as stream:
    rust = {(int(r['ofe']), 1999 + int(r['simulation_year']), int(r['julian_day'])): r
            for r in csv.DictReader(stream)}
with open('output/H11.wat.dat') as stream:
    header = next(line.split() for line in stream if line.lstrip().startswith('OFE '))
    rows = (dict(zip(header, parts, strict=True)) for parts in map(str.split, stream)
            if parts and parts[0].isdigit())
    forest = {(int(r['OFE']), int(r['Y']), int(r['J'])): r for r in rows}
start = date(2000, 1, 1)
days = [start + timedelta(days=i) for i in range((date(2016, 1, 1) - start).days)]
expected = {(i, d.year, d.timetuple().tm_yday) for d in days for i in (1, 2, 3)}
assert forest.keys() == rust.keys() == expected
print('OFE, year, Julian day, field, Forest mm, Rust mm, Forest sum mm, Rust sum mm')
for i in (1, 2, 3):
    keys = sorted(k for k in expected if k[0] == i)
    for name, field in [('UpStrmQ', 'surface_runon_mm'), ('QOFE', 'qofe_mm')]:
        pairs = {k: (float(forest[k][name]), float(rust[k][field])) for k in keys}
        worst = max(keys, key=lambda k: abs(pairs[k][0] - pairs[k][1]))
        print(*worst, name, *pairs[worst], *map(sum, zip(*pairs.values())))
    k = (i, 2014, 290)
    print(*k, 'runon and outflow', forest[k]['UpStrmQ'], forest[k]['QOFE'],
          rust[k]['surface_runon_mm'], rust[k]['qofe_mm'])
PY
