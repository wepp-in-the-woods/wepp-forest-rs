#!/bin/bash
# Qualification only. Use the standalone continental extension for the offline catalog.
set -eu
exec docker run --network none --rm --pull never -u "$(id -u):$(id -g)" \
  -v "$Wp:/workdir/wepppy:ro" -v "$native:/workdir/wepppyo3:ro" \
  -v /workdir/peridot:/workdir/peridot:ro -v /workdir/weppcloud-wbt:/workdir/weppcloud-wbt:ro \
  -v "$R/data:/survey:ro" -v "$U:/probe" -v "$(realpath "$(dirname "$0")"):/analysis:ro" \
  -e PYTHONPATH=/probe:/workdir/wepppy:/workdir/wepppyo3/release/linux/py312:/workdir/peridot:/workdir/weppcloud-wbt \
  -e PYTHONDONTWRITEBYTECODE=1 --entrypoint python wepppy-disturbed-oss:r10-105c6e0 "$@"
