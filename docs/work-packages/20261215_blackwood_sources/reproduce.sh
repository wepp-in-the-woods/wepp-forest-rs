#!/usr/bin/env bash
# From the Rust repository. Optional argument is the calibration scratch directory.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
w=$(mktemp -d "${WORK_ROOT:-/home/workdir}/bw-source.XXXXXXXX")
echo "$w"
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
if [[ $# == 1 ]]; then
    src=$(realpath "$1/bw")
else
    hydro=$pkg/../20261214_blackwood_hydrology
    "$py" -B "$hydro/stage.py" "$w/base"
    "$py" -B - "$hydro" "$w" <<'STAGE'
from pathlib import Path
import sys
sys.path.insert(0, sys.argv[1])
import simulate
root = Path(sys.argv[2]).resolve()
simulate.run.hills = simulate.run.route = lambda *_: None
simulate.trial(root / "base", root / "bw", 0.65, 0.0, 0.25, 0.04, 13, 6)
STAGE
    src="$w/bw"
fi
mkdir "$w/runs" "$w/output"
cp "$src"/runs/{p535.*,*.txt,chan.inp} "$w/runs/"
"$py" -B - "$w/runs/p535.sol" <<'EDIT'
import sys
from pathlib import Path
f=Path(sys.argv[1])
lines=f.read_text().splitlines(keepends=True)
assert lines[0].strip()=="9002" and "'bare'" in lines[-5]
lines[0]="9003\n"
lines[-5]="1 'bare' 0 'sand loam' 0.1\n"
f.write_text("".join(lines))
EDIT
(cd "$w/runs" && sha256sum -c "$pkg/inputs.sha256")
if [[ -z ${FOREST_HILL:-} ]]; then
    mkdir "$w/forest"
    git -C "${FOREST_ROOT:-/workdir/wepp-forest}" archive \
        a5f02931ca89433b8d3fd4cb1b79784edaabffb1 src fpm-src \
        tools/build_wepp_wq_pair.sh tools/build_wepp_wq_library.sh | tar -x -C "$w/forest"
    env -u WQ_RESEARCH_REV bash "$w/forest/tools/build_wepp_wq_pair.sh" \
        "${WQ_ROOT:-/workdir/WEPP-WQ}" "$w/bin"
    FOREST_HILL="$w/bin/wepp_hill"
fi
exe=$(realpath "$FOREST_HILL")
cd "$w/runs"
status=0
"$exe" < p535.run > "$w/log" 2>&1 || status=$?
grep -F 'ENRICH class supply deficit' "$w/log"
test "$status" -eq 1
diff -u "$pkg/failure.txt" <(grep -F 'ENRICH class supply deficit' "$w/log")
