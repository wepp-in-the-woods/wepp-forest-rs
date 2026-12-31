#!/bin/bash
# Requires the R10 offline image and existing WEPPpy test network.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
name=rs5-redis-$$
mkdir "$U/finaltmp" "$U/finalresults"
"$PY" -B "$here/paired.py" "$Wp/tests/microservices/test_disturbed_oss.py" >"$U/test_rs5.py"
umask 077
python3 - "$U" <<'PY'
import sys,secrets
from pathlib import Path
x=Path(sys.argv[1])
s=secrets.token_hex(32)
(x/'smoke-pass').write_text(s+'\n')
(x/'smoke-conf').write_text('save ""\nappendonly no\nrequirepass '+s+'\n')
PY
cat >"$U/smoke.yml" <<END
services:
  weppcloud:
    image: wepppy-disturbed-oss:r10-105c6e0
    volumes:
      - $native:/workdir/wepppyo3:ro
      - /workdir/weppcloud-wbt:/workdir/weppcloud-wbt:ro
      - /workdir/peridot:/workdir/peridot:ro
      - $U/finaltmp:/tmp
      - $PWD/examples:/opt/examples:ro
      - $PWD/tests/fixtures/channel-runon:/opt/channel:ro
      - $H/fourth:/opt/r6:ro
      - $R/data:/opt/catalog:ro
      - $Z/survey:/opt/survey:ro
      - $U/finalresults:/opt/receipt
      - $Z/793:/opt/r8-793:ro
      - $Z/air/blocks:/opt/air:ro
      - $U/units.json:/opt/rs5-units.json:ro
      - $U/forest_soils.so:/workdir/wepppyo3/release/linux/py312/wepppyo3/forest_soils.so:ro
      - $U/test_rs5.py:/workdir/wepppy/tests/microservices/test_disturbed_oss.py:ro
    environment:
      REDIS_HOST: $name
      TEST_FOREST_SOIL_EXPORTER: /opt/forest
      REDIS_URL: redis://$name:6379/0
      REDIS_PASSWORD_FILE: /run/secrets/redis_password
secrets:
  redis_password:
    file: $U/smoke-pass
END
redis_id=$(docker run --pull never -d --rm --user "$(id -u):$(id -g)" --network wepppy-net --name "$name" --tmpfs /data -v "$U/smoke-conf:/tmp/redis.conf:ro" redis:latest redis-server /tmp/redis.conf)
trap 'docker stop "$redis_id" >/dev/null; rm -f "$U/smoke-pass" "$U/smoke-conf"' EXIT
export WCTL_COMPOSE_FILE_EXTRAS="$U/smoke.yml"
cd "$Wp"
wctl run-pytest --profile python -- tests/microservices/test_disturbed_oss.py::test_recipe -xqs
