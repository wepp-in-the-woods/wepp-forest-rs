#!/usr/bin/env bash
# Supply the completed 20261214_disturbed_equifinality workspace.
set -euo pipefail
work=$(realpath "$1")
pkg=$(dirname "$(realpath "$0")")
eq="$pkg/../20261214_disturbed_equifinality"
fr=${FOREST_REPO:-/workdir/wepp-forest}
export OPENWEPP=${OPENWEPP:-/workdir/openWEPP}
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
export OPENBLAS_NUM_THREADS=1 TMPDIR="$work" MPLCONFIGDIR="$work/mpl"
echo "65b564c88c08b7b90a5c220634ac1e24d5f0b64209a5aef4afc90b0e1ebd95fe  $OPENWEPP/target/release/openwepp-cli-hill" | sha256sum -c -
mkdir "$work/trace-old" "$work/probe-open"
git -C "$fr" archive f24c957e3633898e0fd4cbbea5ae08c781f29dba src | tar -C "$work/trace-old" -xf -
(cd "$work/trace-old"; patch --fuzz=0 -p1 < "$pkg/trace-old.patch"; PATH=/usr/bin:/bin:$PATH make -C src -j12 wepp_hill > build.log 2>&1)
"$py" -B "$eq/native.py" "$work/distinct" "$work/trace-old/src/wepp_hill" "$work/trace-old/results"
"$py" -B "$pkg/open.py" "$work"
"$py" -B "$pkg/analyze.py" "$work"
v9=docs/work-packages/20260817-c3-woody-v3-v5-oracle-reconciliation-001/artifacts/v9
git -C "$OPENWEPP" archive 6a5da664d206070706752e6764986eb5347bf91e Cargo.toml Cargo.lock src crates rust-toolchain.toml "$v9"/{openwepp_c3_woody_v9_vectors.json,runtime_descriptor.json} |tar -C "$work/probe-open" -xf -
(cd "$work/probe-open"; patch --fuzz=0 -p1 < "$pkg/open.patch"; cargo build --locked --release -p openwepp-runner --bin openwepp-cli-hill)
"$py" -B "$pkg/open.py" "$work" --observe
"$py" -B "$pkg/components.py" "$work"
"$py" -B "$pkg/matched.py" "$work"
"$py" -B "$pkg/plot.py" "$work"
for f in "$work/peak-study/"*.csv; do cmp "$f" "$pkg/$(basename "$f")"; done
