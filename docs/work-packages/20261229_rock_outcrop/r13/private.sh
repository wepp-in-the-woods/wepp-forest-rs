#!/bin/bash
set -eu
here=$(realpath "$(dirname "$0")")
image=$(docker inspect r11-private-worker --format '{{.Image}}')
test "$image" = sha256:f6dd8c10bf595644a175f7598317c075801dd29c5be05db3db32b0516183c91f
# Preserve both path spellings for archived absolute links.
x=$(realpath "$X")
g=$(realpath "$G")
cmd=$1
target="/study/$cmd.py"
if [ "$cmd" = publish ]; then target="$x/publish.py"; fi
shift
docker run --network none --pull never --rm -u "$(id -u):$(id -g)" \
  -v "$L/candidate:/workdir/wepppy:ro" -v "$here:/study:ro" \
  -v "$x:$x" -v "$x:$X" -v "$g:$G:ro" -v "$g:$g:ro" \
  -e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=1 -e PYTHONPATH=/workdir/wepppy:/workdir/wepppyo3/release/linux/py312 \
  -w /workdir/wepppy --entrypoint /opt/venv/bin/python "$image" -Bu "$target" "$x" "$@"
