#!/usr/bin/env bash
# Manual Stage 2A.3 bounded study from the repository root after uv sync --locked.
set -euo pipefail
s=docs/work-packages/20261221_spatial_convergence
a=docs/work-packages/20261221_hydrology_architecture
b=docs/work-packages/20261221_conservative_water_state
p=.venv/bin/python
w=$(mktemp -d)
echo "$w"
pin=716195208cb3180badb45b9b36b46099d9d30dee
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$w/native"
echo "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7  $w/native" | sha256sum -c -
chmod +x "$w/native"
"$p" -B "$b/build_water.py" "$w" fixed "$pin"
cp "$w/fixed" "$w/plain"
for name in mesh probe pulse; do
    "$p" -B "$s/build_mesh.py" "$w" "$name"
done
cp "$w/mesh" "$w/control"
(cd "$w/mesh-src" && cargo test --release --locked --lib profile_transitions --target-dir target)
cargo test --locked --lib -- continuous::wave::tests continuous::hourly::tests \
    --include-ignored --nocapture --test-threads=1 >"$w/physics.log" 2>&1
diagnostic() { taskset -c 8-29,31-47 "$p" -B "$@"; }
diagnostic "$b/histories.py" "$w" fixed plain > "$w/fixed.runs"
diagnostic "$b/histories.py" "$w" mesh-profile mesh-1 mesh-2 mesh-5 mesh-20 mesh-10 control > "$w/mesh.runs"
diagnostic "$b/histories.py" "$w" probe-profile probe-1 probe probe-2 probe-5 probe-20 probe-10 > "$w/probe.runs"
for name in mesh probe; do
    diagnostic "$s/nested.py" "$w" "$name" > "$w/nest$name.runs"
done
diagnostic "$s/pulse_runs.py" "$w" > "$w/pulse.runs"
diagnostic "$a/bench.py" "$w" daily control plain --daily
diagnostic "$a/bench.py" "$w" check control plain --challenge --daily
modes=(native plain fixed mesh-2 mesh-profile)
taskset -c 6 "$p" -B "$a/bench.py" "$w" final "${modes[@]}"
taskset -c 6 "$p" -B "$a/bench.py" "$w" common "${modes[@]}" --common
"$p" -B "$s/study.py" "$w" "$w/results"
"$p" -B "$s/products.py" "$w" "$w/results"
"$p" -B "$s/check.py" "$w" "$w/results"
{
    echo 'cells,dt_s,rise_m2_s,exact_rise_m2_s,recession_m2_s,exact_recession_m2_s'
    sed -n 's/.*PLANE //p' "$w/physics.log" | tr ' ' ,
} > "$w/results/plane.csv"
