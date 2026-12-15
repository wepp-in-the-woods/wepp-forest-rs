#!/usr/bin/env bash
# Run from the Rust checkout. All compilation and model writes stay in scratch.
set -euo pipefail
pkg=$(cd "$(dirname "$0")" && pwd)
forest=${FOREST_REPO:-/workdir/wepp-forest}
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
ref=${CENSUS:-/workdir/hand-to-mouth-fixed-census-20261006-v2}
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/topanga-mutations.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl"
mkdir "$work/native" "$work/rust"
git -C "$forest" archive 23918d27f54dde8e45ee55b244080f1091fec517 src fpm-src docs/release-notes/wepp_261010/render_mutation_figures.py | tar -x -C "$work/native"
git archive c1cb58f64d9c6dba202cb24634e812a22786279c | tar -x -C "$work/rust"
bash "$pkg/build-forest.sh" "$work/native" > "$work/forest.log" 2>&1
(
    cd "$work/rust"
    cargo build --release --locked
    cp target/release/wepp-forest-rs ../plain-rust
    patch --fuzz=0 -p1 < "$pkg/rust-observer.patch"
    cargo build --release --locked
)
"$py" -B "$pkg/replay.py" "$ref" "$work" "$work/plain-rust" --jobs "${JOBS:-32}"
"$py" -B "$pkg/extract.py" "$ref" "$work"
"$py" -B "$pkg/analyze.py" "$ref" "$work"
"$py" -B "$pkg/incongruence.py" "$work"
"$py" -B "$pkg/figures.py" "$work/native" "$work"
"$py" -B "$pkg/report.py" "$work"
for name in counts presence parity largest case-results strata responses directions incongruence label-disagreements; do
    cmp "$work/$name.csv" "$pkg/$name.csv"
done
echo "$work/topanga-mutations.pdf"
