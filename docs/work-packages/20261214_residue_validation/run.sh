#!/usr/bin/env bash
# Run from the Rust checkout. All inputs, binaries and outputs stay in scratch.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
cal="$pkg/../20261214_cedar_calibration"
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/residue-validation.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
export CARGO_TARGET_DIR="$work/srcbuild/target"
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
mkdir "$work/srcbuild" "$work/results"
git archive 83c9e5d4fbb6ddd6254f8e16d7a3bb4d7bf72dc4 Cargo.toml Cargo.lock src examples third_party | tar -x -C "$work/srcbuild"
(
    cd "$work/srcbuild"
    cargo build --release --locked
    cp target/release/wepp-forest-rs ../current
    patch --fuzz=0 -p1 < "$pkg/even.patch"
    cargo build --release --locked
    cp target/release/wepp-forest-rs ../even
)
cd "$work"
"$py" -B "$pkg/gauge.py" "$work"
"$py" -B "$cal/frost/enable.py" /workdir/warming-rrinit-20261006/snapshot "$work/source"
for mode in current even; do
    "$py" -B "$pkg/replay.py" "$work" "$mode"
done
for site in 14139800 10336660; do
    "$py" -B "$pkg/sediment.py" "$work" "$site"
    cmp "${site}_current/checksums" "${site}_even/checksums"
done
diff -qr cedar_current/runs cedar_even/runs
for mode in current even; do
    for site in cedar 10336660 14139800; do
        root="${site}_${mode}"
        "./$mode" pass-boundary "$root/runs/pw0.run" --forest-sources > "$root/pass.csv"
    done
done
"$py" -B "$pkg/passes.py" "$work" "$work/results"
"$py" -B "$pkg/compare.py" "$work" "$work/results"
"$py" -B "$pkg/figure.py" "$work/results"
for file in "$pkg"/*.csv; do
    cmp "$file" "$work/results/$(basename "$file")"
done
