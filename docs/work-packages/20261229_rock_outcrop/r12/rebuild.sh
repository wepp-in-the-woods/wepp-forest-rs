#!/bin/bash
# The repeat uses a fresh worker filesystem and the R11 worker image.
set -eu
src=/wc1/runs/wa/warming-championship
image=$(docker inspect r11-private-worker --format '{{.Image}}')
test "$image" = sha256:06f4391285acdbac84d909192565eb2d3b59d557a55b62c928b3863e81c62fb4
docker exec r11-private-worker python -B /ops/identity.py >"$X/identity.json"
cmp "$X/identity.json" "$K/r11/restored-engine.json"
PYTHONPATH="$LIB:$R" "$PY" -B -c 'import sys,footprints as f;from pathlib import Path; f.extract("CE",Path(sys.argv[1]),Path(sys.argv[2]))' "$src" "$X"
cmp "$X/CE.json" "$U/CE.json"
job=$(mktemp -d "$L/state/r12.XXXXXXXX")
ln -s "$job" "$X/job"
cp "$X"/CE.{json,keys} "$J"/{produce,alternative}.py "$X/job/"
cp "$U"/cache/survey-v2/*json "$X/job/batch.json"
"$PY" -B "$J/labels.py" prepare
cp "$X/labels.json" "$X/job/"
for stage in produce alternative; do
  docker exec r11-private-worker python -Bu "/state/$(basename "$job")/$stage.py"
done
diff -qr "$X/job/CE" "$X/job/repeat"
diff -qr "$X/job/CE" "$U/CE"
cp -r "$X/job"/{CE,units.json,alternative} "$X/"
ln -s CE "$X/soils"
ln -s "$U/read" "$X/read"
PYTHONPATH="$R" "$PY" -B -c 'from audit import *
x=Path(sys.argv[1])
r=audit(x,Path(sys.argv[2]),"CE",read(x/"units.json"),[])
print(r)
assert r==read(Path(sys.argv[3]))["CE"]' "$X" "$E" "$R/results/region.json"
