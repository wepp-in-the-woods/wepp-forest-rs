#!/usr/bin/env bash
# Manual Linux reproduction from the repository root. Bounded manifest only.
set -euo pipefail
h=docs/work-packages/20261221_hydrology_hardening
a=docs/work-packages/20261221_hydrology_architecture
p=.venv/bin/python
w=$(mktemp -d)
echo "$w"
pin=5cc787533eee7746b763102e0e27f1aab820777d
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$w/native"
echo "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7  $w/native" | sha256sum -c -
chmod +x "$w/native"
historical_build() { "$p" -B "$a/build.py" "$w" "$@"; }
diagnostic_build() { "$p" -B "$h/scratch.py" "$w" "$@"; }
measure_series() { taskset -c 6 "$p" -B "$a/bench.py" "$w" "$@"; }
historical_build control 173f487f5c79a608865d7c9fc9c0956d915071c7
historical_build trial beda897596924df721f208acbde3e44b3494c27a
historical_build frozen beda897596924df721f208acbde3e44b3494c27a --probe
historical_build parent af763c8e --mesh
historical_build prior af763c8e --mesh --probe
historical_build fixed "$pin"
cp "$w/fixed" "$w/plain"
diagnostic_build structure 503225e2
diagnostic_build reuse 69750f38
diagnostic_build flat 71df2120
diagnostic_build skip 928d79a4
diagnostic_build pre 71df2120 --observe
diagnostic_build candidate "$pin"
diagnostic_build audited "$pin" --observe

measure_series base native control trial parent-20 parent-5
measure_series buffers native control structure-20 reuse-20
measure_series storage native control reuse-20 flat-20
measure_series common native control parent-20 flat-20 --common
measure_series scheduling native control flat-20 skip-20
measure_series final native control plain parent fixed parent-20 candidate-20 parent-5 candidate-5
measure_series profile frozen prior-20 prior-5 --once
measure_series reference frozen --challenge --daily
measure_series stress prior-20 prior-5 --challenge --daily
measure_series before control parent parent-20 parent-5 --daily
measure_series structural structure-20 structure-5 --once
measure_series parentfixed prior --once
measure_series preschedule pre-20 pre-5 --once
measure_series oldstress pre-20 pre-5 --challenge --daily
measure_series fixedstress prior --challenge --daily
measure_series challenge audited-20 audited-5 --challenge --daily
measure_series original audited --challenge --daily
measure_series detail audited-20 audited-5 audited --once
measure_series refine audited-1 audited-2 audited-10 --once
measure_series daily plain fixed candidate-20 candidate-5 --daily
mkdir "$w/control-check"
cp "$w/parent" "$w/control-check/plain"
"$p" -B "$a/bench.py" "$w/control-check" compat plain --once
mv "$w/control-check/compat" "$w/compat"

# Historical harvest.py uses these two binary names.
cp "$w/candidate" "$w/mesh"
cp "$w/parent" "$w/sparse"
"$p" -B "$a/harvest.py" "$w" > "$w/harvest.csv"
diff -u "$a/harvest.csv" "$w/harvest.csv"
"$p" -B "$a/score.py" "$w"/{base,final}/raw.csv > "$w/scores.csv"
"$p" -B "$h/results.py" "$w" "$w/results"
"$p" -B "$a/work.py" "$w" profile:base:prior-20:parent-20 \
    detail:final:audited-20:candidate-20 detail:final:audited-5:candidate-5 \
    detail:final:audited:fixed > "$w/results/work.csv"

# One-off H02 instrumentation of the frozen model only.
for mode in matched wide; do
    source_dir="$w/$mode-src"
    mkdir "$source_dir"
    cp -a "$w/frozen-src"/{src,Cargo.toml,Cargo.lock,third_party,docs,examples,tests} "$source_dir"
    wide=false
    if [[ "$mode" == wide ]]; then wide=true; fi
    "$p" -B "$h/layers.py" "$source_dir" "$wide"
    (cd "$source_dir" && cargo build --release --locked --target-dir target)
    cp "$source_dir/target/release/wepp-forest-rs" "$w/$mode"
    PYTHONPATH="$a" "$p" -B - "$w" "$mode" <<'PY'
from bench import execute, Path
import sys
root, mode = Path(sys.argv[1]), sys.argv[2]
for idx in (1641, 485):
    result = execute(root, root / (mode + "-runs") / str(idx), idx, mode, daily=True)
    if not result[-1]:
        raise SystemExit((idx, result))
PY
done
cmp "$w/matched-runs/485/out" "$w/reference/485/1/frozen/out"
"$p" -B "$h/drift.py" "$w" "$w/results"
