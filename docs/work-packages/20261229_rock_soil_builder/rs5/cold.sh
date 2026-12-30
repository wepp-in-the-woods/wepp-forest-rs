#!/bin/bash
set -eu
id=$(docker run --pull never --network none --rm -d --tmpfs /data redis:latest redis-server --save "" --appendonly no)
trap 'docker stop "$id" >/dev/null' EXIT
docker run --network "container:$id" --rm --pull never -u "$(id -u):$(id -g)" \
  -v "$Wp:/workdir/wepppy:ro" -v "$native:/workdir/wepppyo3:ro" \
  -v "$U/forest_soils.so:/workdir/wepppyo3/release/linux/py312/wepppyo3/forest_soils.so:ro" \
  -v /workdir/peridot:/workdir/peridot:ro -v /workdir/weppcloud-wbt:/workdir/weppcloud-wbt:ro \
  -v "$R/data:/survey:ro" -v "$U:/probe" -v "$U/cold:/tmp" -v "$(realpath "$(dirname "$0")"):/analysis:ro" \
  -e PYTHONPATH=/workdir/wepppy:/workdir/wepppyo3/release/linux/py312:/workdir/peridot:/workdir/weppcloud-wbt \
  -e WEPPPY_PROJECT_CONFIG_READER_ENABLED=true -e REDIS_HOST=localhost -e REDIS_URL=redis://localhost:6379/0 \
  -e PYTHONDONTWRITEBYTECODE=1 --entrypoint python wepppy-disturbed-oss:r10-105c6e0 /analysis/restart.py "$1"
