#!/usr/bin/env bash
# Manual bounded qualification from the repository root after uv sync --locked.
set -euo pipefail
w=docs/work-packages/20261221_conservative_water_state
a=docs/work-packages/20261221_hydrology_architecture
h=docs/work-packages/20261221_hydrology_hardening
s=$(mktemp -d)
echo "$s"
p=.venv/bin/python
old=0269870af97f029c23c6939b1f008f1acaa42525
pin=716195208cb3180badb45b9b36b46099d9d30dee
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$s/native"
echo "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7  $s/native" | sha256sum -c -
chmod +x "$s/native"

mkdir "$s/matched-src"
git archive beda897596924df721f208acbde3e44b3494c27a Cargo.toml Cargo.lock src third_party docs examples tests | tar -xC "$s/matched-src"
PYTHONPATH="$a" "$p" -B -c "from build import probe,Path;probe(Path('$s/matched-src/src/continuous'))"
"$p" -B "$h/layers.py" "$s/matched-src" false
(cd "$s/matched-src" && cargo build --release --locked --target-dir target)
cp "$s/matched-src/target/release/wepp-forest-rs" "$s/matched"
PYTHONPATH="$a" "$p" -B - "$s" <<'PY'
import sys
from bench import execute, Path
w=Path(sys.argv[1])
for i in (1641,485):
    assert execute(w,w/'matched-runs'/str(i),i,'matched',daily=True)[-1]
PY
"$p" -B "$w/baseline.py" "$s"

"$p" -B "$h/scratch.py" "$s" prior "$old" --observe
"$p" -B "$h/scratch.py" "$s" parent "$old"
"$p" -B "$a/build.py" "$s" control "$old"
cp "$s/control" "$s/base"
for name in fixed candidate audited; do
    "$p" -B "$w/build_water.py" "$s" "$name" "$pin"
done
cp "$s/fixed" "$s/plain"

diagnostic() { taskset -c 8-23 "$p" -B "$@"; }
diagnostic "$w/histories.py" "$s" prior prior-5 prior-20 control base parent-5 parent-20 > "$s/oldruns"
diagnostic "$w/histories.py" "$s" audited audited-5 audited-20 fixed candidate-5 candidate-20 plain > "$s/newruns"
diagnostic "$a/bench.py" "$s" daily control plain fixed candidate-20 candidate-5 --daily
diagnostic "$a/bench.py" "$s" check control plain --challenge --daily
for mode in base fixed; do
    (cd "$s/hist/1/$mode/runs" && WEPP_DISTRIBUTED=1 "$s/$mode" run ./*.toml --trace 4 6 >/dev/null 2>"$s/$mode.trace")
    (cd "$s/hist/1143/$mode/runs" && WEPP_DISTRIBUTED=1 "$s/$mode" run ./*.toml --trace 3 129 >/dev/null 2>"$s/$mode.1143")
done
diagnostic "$w/balances.py" "$s" "$s/results"
"$p" -B "$w/build_water.py" "$s" paired "$pin"
(cd "$s/hist/485/fixed/runs" && WEPP_DISTRIBUTED=1 "$s/paired" run ./*.toml >/dev/null 2>"$s/pairlog")
"$p" -B "$w/pair.py" <"$s/pairlog" >"$s/results/pair.csv"
diagnostic "$w/consumers.py" "$s" "$s/results"
modes=(native control plain base fixed parent-20 candidate-20 parent-5 candidate-5)
taskset -c 6 "$p" -B "$a/bench.py" "$s" final "${modes[@]}"
taskset -c 6 "$p" -B "$a/bench.py" "$s" common "${modes[@]}" --common
"$p" -B "$w/consumers.py" "$s" "$s/results" scores
test "$(wc -l < "$s/results/misses.csv")" -eq 1
