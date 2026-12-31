#!/bin/bash
set -euo pipefail
k=$(dirname "$(realpath "$0")")/..
s="$k/../20261229_rock_soil_builder/rs5"
docker exec r11-private-worker python -B /ops/identity.py >"$X/worker.json"
diff <(jq -S . "$X/worker.json") "$k/r12_refresh/runtime.json"
cmp "$L/image/r11-runtime.json" "$k/r12_refresh/inventory.json"
PYTHONPATH="$LIB:$s" "$PY" -B -c 'import sys,footprints; from pathlib import Path; footprints.extract("BL", Path("/wc1/runs/gr/graceful-ratification"), Path(sys.argv[1]))' "$X"
cmp "$X/BL.json" "$U/BL.json"
job=$(mktemp -d "$L/state/r13.XXXXXXXX")
ln -s "$job" "$X/job"
cp "$X"/BL.{json,keys} "$job/"
cp "$U"/cache/survey-v2/*json "$job/batch.json"
sed 's/CE/BL/g' "$k/r12/produce.py" > "$job/produce.py"
docker exec r11-private-worker python -Bu "/state/$(basename "$job")/produce.py"
diff -qr "$job/BL" "$job/repeat"
diff -qr "$job/BL" "$U/BL"
cp -r "$job"/{BL,units.json} "$X/"
echo 'RS5 artifacts reproduced'
