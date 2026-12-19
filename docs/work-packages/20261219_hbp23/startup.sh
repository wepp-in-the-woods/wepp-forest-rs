#!/usr/bin/env bash
# Use the checked-in release and a separate candidate package, never edit the pins.
set -euo pipefail
stage=$(realpath "$1")
consumer=$(realpath "${2:-../wepppy}")
py="$consumer/.venv/bin/python"
ref=3a8cd83dad2941ed29f6b175832a7bbd2c74e8be
parent=6c12fb0679f34551933e45ef4fcc94258deaad5f2da725f652f6feb7c3e7f023
extension=wepppyo3/wepp_interchange/wepp_interchange_rust.so
for path in docker/Dockerfile docker/Dockerfile.test .github/workflows/publish-weppcloud-image.yml; do
    test "$(grep -oE 'WEPPPYO3_REF=[a-f0-9]{40}' "$consumer/$path")" = "WEPPPYO3_REF=$ref"
done
test "$(git -C ../wepppyo3 show "$ref:release/linux/py312/$extension" | sha256sum | cut -d' ' -f1)" = "$parent"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
pre=docker/wepppyo3-interchange-preflight.py
test=tests/docker/unit/test_wepppyo3_interchange_startup_contract.py
git -C "$consumer" archive HEAD docker "$test" | tar -x -C "$work"
cd "$work"
export WEPPPYO3_INTERCHANGE_RELEASE_ROOT="$stage" PYTHONPATH="$stage:$consumer"
candidate=$(sha256sum "$stage/$extension" | cut -d' ' -f1)
if "$py" -B "$pre" > stale.log 2>&1; then exit 1; fi
grep -F "expected SHA256 $parent, found $candidate" stale.log
sed -i "s/$parent/$candidate/" "$pre" "$test"
"$py" -B "$pre"
"$py" -B -m pytest -q "$test"
