#!/bin/bash
set -euo pipefail
l=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
image=wepppy-disturbed-oss:r11-7f48029

run_r11() {
    local checkout="$l/candidate" net
    local -a launch=()
    if [[ $image == *r10-* ]]; then checkout="$l/r10-src"; fi
    net=$(cat "$l/state/network")
    test "$(docker inspect "$net" --format '{{.HostConfig.NetworkMode}}')" = none
    if [[ -n ${service:-} ]]; then launch=(-d --name "$service"); fi
    docker run "${launch[@]}" --pull never --rm --network "container:$net" \
      --user "$(id -u):$(id -g)" --group-add 1002 --env-file "$l/state/env" \
      -v "$checkout:/workdir/wepppy:ro" -v /workdir/weppcloud-wbt:/workdir/weppcloud-wbt:ro \
      -v /workdir/peridot:/workdir/peridot:ro -v "${SURVEY:?}:/opt/survey:ro" -v "$l/wc1:/wc1" -v "$l/ops:/ops:ro" \
      -v "$l/state:/state" -v "${CATALOG:?}:/opt/catalog:ro" -v "$l/tmp:/checks:ro" \
      -w /workdir/wepppy --entrypoint /opt/venv/bin/python "$image" -Bu "$@"
}
