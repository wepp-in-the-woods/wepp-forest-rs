#!/usr/bin/env bash
# From wepp-forest-rs, give a new scratch directory and a Forest clone.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?supply a new directory}")
forest=$(realpath "${2:?supply a Forest clone}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
git -C "$forest" archive a430e57c95d2b0089858a50c3f963b3d048aee4a src fpm-src | tar -xC "$work"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../clean_hill
    patch --fuzz=0 -p2 <"$pkg/p43_native.diff"
    make -j12 wepp_hill
) >"$work/build.log" 2>&1
for lane in clean native parent fixed; do
    python3 -B tools/stage_hillslope.py watchlist/p43/p43.run "$work/$lane"
done
(cd "$work/clean/runs" && "$work/clean_hill" <p43.run >../log)
(cd "$work/native/runs" && "$work/src/wepp_hill" <p43.run >../log)
for field in wat element; do
    cmp "$work/clean/output/H43.$field.dat" "$work/native/output/H43.$field.dat"
done
for lane in parent fixed; do
    rev=7224fd710900548beb5e91b804e96600cf4d61c4
    if [[ $lane == fixed ]]; then rev=a79be75cc8530508cf3f47bed458e8a01b1e8fdc; fi
    dir="$work/$lane"
    git archive "$rev" Cargo.lock Cargo.toml src examples third_party | tar -xC "$dir"
    python3 - "$dir/src/continuous/mod.rs" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
s = p.read_text()
for tag, marker, values in [
    ("IN", "deep += column.percolate(hour_input);", "daily_fin, hour_input"),
    ("OUT", "tile += drained;", "lat, overflow"),
]:
    assert s.count(marker) == 1
    s = s.replace(marker, f'''
    if year == 38 && (328..=338).contains(&julian) {{
        let stocks = column.layers.iter().map(|l| format!("{{:e}}", l.st)).collect::<Vec<_>>();
        eprintln!("{tag} {{}} {{}} {{}} {{}} {{:e}} {{:e}} {{}}", year, julian, index + 1,
                  hour + 1, {values}, stocks.join(" "));
    }}
    ''' + marker)
p.write_text(s)
PY
    (
        cd "$dir"
        export CARGO_TARGET_DIR="$dir/target"
        cargo build --release --locked --bin wepp-forest-rs >build.log 2>&1
        target/release/wepp-forest-rs run runs/p43.run >daily.csv 2>log
    )
done
python3 - "$work" <<'PY'
from pathlib import Path
from struct import pack
import sys

def read(lane):
    rows = {}
    with (Path(sys.argv[1]) / lane / "log").open() as stream:
        for line in stream:
            row = line.split()
            if row[:1] == ["IDAT"]:
                print(line.strip())
            elif row and row[0] in ("IN", "OUT"):
                key = (*map(int, row[1:5]), row[0])
                assert key not in rows
                rows[key] = pack("6f", *map(float, row[5:]))
    assert len(rows) == 11 * 11 * 24 * 2
    return rows

native, parent, fixed = map(read, ("native", "parent", "fixed"))
assert parent.keys() == native.keys()
first = min(key for key in native if native[key] != parent[key])
assert first == (38, 329, 1, 1, "IN")
assert parent[first][8:] == native[first][8:]  # All four entering stocks
assert parent[first][:8] == pack("2f", 9.45173379e-5, 3.93822256e-6)
assert native[first][:8] == pack("2f", 0., 0.)
assert sum(parent[k] != native[k] for k in native) == 5144
assert fixed == native
print(len(fixed), "hourly input and output records match in single precision")
PY
