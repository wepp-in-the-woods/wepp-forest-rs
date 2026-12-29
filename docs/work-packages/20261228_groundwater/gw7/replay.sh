#!/usr/bin/env bash
# Private GW7 qualification only. No shared installation or release publication.
set -euo pipefail
F=$(realpath "${1:?GW6 replay root}")
W=$(realpath "${2:?WEPPpy GW7 checkout}")
N=$(realpath "${3:?wepppyo3 checkout with committed 190f86a binaries}")
X=$(realpath "${4:?fresh scratch path}")
R=$PWD
P=$R/docs/work-packages/20261228_groundwater
G=$P/gw7
rev=a800d3e425b089553c83e9bc9be68e38abb651e4
lib=$N/release/linux/py312/wepppyo3
native=1b29710a35a14aee9fd415b2d12c9199f9b6815ac0ad82b48832b04d4be7ae63
test "$(git -C "$N" rev-parse HEAD)" = 190f86abd66cc798b5f8272f41c6321be372f23e
echo "$native  $lib/wepp_interchange/wepp_interchange_rust.so" | sha256sum -c -
mkdir -p "$X"
mkdir "$X/code" "$X/pair" "$X/env"
export TMPDIR=$X
git archive "$rev" Cargo.lock Cargo.toml src third_party examples | tar -x -C "$X/code"
(
    cd "$X/code"
    for path in docs tests README.md tools diagnostics; do ln -s "$R/$path" "$path"; done
    git apply "$P/gw5/writer.patch"
    cp "$P/gw5/projection.rs" src/continuous/parquet/
    git apply "$P/gw6/connect.patch"
    cp "$P/gw6"/{connected,groundwater_reports,groundwater_restart}.rs src/
    git apply "$G/staged.patch"
    cargo fmt --all --check
    cargo build --locked --release
    cargo test --locked --workspace
)
exe=$X/code/target/release/wepp-forest-rs
WEPP_FOREST_TEST_BIN="$exe" "$R/.venv/bin/python" -B -m unittest discover -s tools
sha=$(sha256sum "$exe" | cut -d' ' -f1)
for suffix in '' _hill; do cp "$exe" "$X/pair/wepp_forest_rs_261228$suffix"; done
PYTHONPATH="$R/tools" "$R/.venv/bin/python" -B - "$X/pair" "$rev" "$(date -u +%FT%TZ)" <<'PY'
import sys
from pathlib import Path
from release_sidecars import write_pair
write_pair(Path(sys.argv[1]), "261228", sys.argv[2], "feature/distributed-hillslope-hydrology",
           sys.argv[3], candidate=True)
PY
python3.12 -m venv --without-pip "$X/env"
E=$X/env/bin/python
S=$X/env/lib/python3.12/site-packages
echo "$R/.venv/lib/python3.12/site-packages" > "$S/project.pth"
uv pip install --python "$E" redis==8.1.0 toml==0.10.2
mkdir "$S/wepppyo3"
cp "$lib/__init__.py" "$S/wepppyo3/"
cp -r "$lib/wepp_interchange" "$S/wepppyo3/"
legacy=$W/wepp_runner/bin
PYTHONPATH="$W" "$E" -B "$P/gw3/qualify.py" "$legacy/wepp_forest_rs_261222"
PYTHONPATH="$W" "$E" -B "$G/replay.py" "$F/runs" "$X/result" "$X/pair" "$legacy" "$sha" "$rev" "$native"
"$E" -B - "$G/evidence.json" "$X/result/evidence.json" <<'PY'
import json, sys
from pathlib import Path
a,b=[json.loads(Path(p).read_bytes()) for p in sys.argv[1:]]
# Compiled paths, build time, and the reroute's relative generation path
# affect identity. Those digests were checked against the new files at run time.
for key in ("original","restored","passes","legacy_files","legacy_binary","extensions","gw6_matches"):
    assert a[key]==b[key],key
for case in ("migrated","reroute","explicit_hourly_pack"):
    for data in (a,b):
        del data[case]["watershed"]
    assert a[case]==b[case],case
print("GW7 matched the archived results")
PY
