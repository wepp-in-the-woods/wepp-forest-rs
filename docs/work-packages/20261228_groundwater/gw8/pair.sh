#!/usr/bin/env bash
set -euo pipefail
R=$PWD
G=docs/work-packages/20261228_groundwater/gw8
X=$(realpath "${1:?empty scratch directory}")
W=$(realpath "${2:?WEPPpy checkout}")
E="${3:?Python with WEPPpy and pinned native reader}"
F=$(realpath "${4:?GW6 replay}")
A=$(realpath "${5:?GW7a checks}")
rev=$(git rev-parse HEAD)
native=1b29710a35a14aee9fd415b2d12c9199f9b6815ac0ad82b48832b04d4be7ae63
mkdir "$X/pair"
exe=target/release/wepp-forest-rs
sha=$(sha256sum "$exe" | cut -d' ' -f1)
for suffix in '' _hill; do cp "$exe" "$X/pair/wepp_forest_rs_261228$suffix"; done
PYTHONPATH="$R/tools" "$R/.venv/bin/python" -B - "$X/pair" "$rev" "$(date -u +%FT%TZ)" <<'PY'
import sys
from pathlib import Path
from release_sidecars import write_pair
write_pair(Path(sys.argv[1]), "261228", sys.argv[2], "feature/distributed-hillslope-hydrology",
           sys.argv[3], candidate=True)
PY
PYTHONPATH="$W" "$E" -B "$G/replay.py" "$F/runs" "$X/result" "$X/pair" "$W/wepp_runner/bin" "$sha" "$rev" "$native" "$A/checks"
