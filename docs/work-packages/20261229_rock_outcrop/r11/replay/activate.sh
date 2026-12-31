#!/bin/bash
# Only for the private Forest smoke deployment. Run drain.sh before replacing an active group.
source "$(dirname "$0")/runtime.sh"
cd "$l"
case "$1" in
    candidate) launch=serve; check=smoke;;
    previous) launch=withdraw; check=withdraw_check; image=wepppy-disturbed-oss:r10-105c6e0;;
    *) exit 2;;
esac
for role in web engine worker browse; do
    bash "ops/$launch.sh" "$role"
done
run_r11 /ops/ready.py
docker logs r11-private-worker 2>&1 | grep -q 'Listening on default' || {
    for i in {1..180}; do
        sleep 2
        if docker logs r11-private-worker 2>&1 | grep -q 'Listening on default'; then break; fi
    done
}
docker logs r11-private-worker 2>&1 | grep 'Listening on default'
bash ops/audit.sh "$1"
run_r11 "/ops/$check.py"
