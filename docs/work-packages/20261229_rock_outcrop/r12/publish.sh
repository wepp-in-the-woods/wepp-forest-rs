#!/bin/bash
set -eu
here=$(realpath "$(dirname "$0")")
x=$(realpath "$X")
image=$(docker inspect r11-private-worker --format '{{.Image}}')
test "$image" = sha256:06f4391285acdbac84d909192565eb2d3b59d557a55b62c928b3863e81c62fb4
docker run --network none --pull never --rm -u "$(id -u):$(id -g)" \
  -v "$L/candidate:/workdir/wepppy:ro" -v "$here:/study:ro" -v "$x:$x" \
  -e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=1 -e PYTHONPATH=/workdir/wepppy:/workdir/wepppyo3/release/linux/py312 \
  -w /workdir/wepppy --entrypoint /opt/venv/bin/python "$image" -Bu /study/publish.py "$x" "$@"
