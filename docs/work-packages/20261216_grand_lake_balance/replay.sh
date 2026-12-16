#!/usr/bin/env bash
# Run from the Rust checkout. Use only source objects from the two specified commits.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
forest=$(realpath "${1:?Supply the local wepp-forest repository path}")
rust_rev=8081723bd0cc3d4eaf98ca98a608f50990d6e8fa
forest_rev=c44393b5c0fe3bf0611a3c47cc3ef63e411d16ef
case ${2:-parent} in
    parent) ;;
    corrected)
        rust_rev=8b8394d64922f45aceca0958a6a85fd90fe54da7
        forest_rev=f8152d728b2c05fd659055947f714ffb56d82e28 ;;
    *) echo "Expected parent or corrected" >&2; exit 2 ;;
esac
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work"/{rust,forest}
git archive "$rust_rev" | tar -x -C "$work/rust"
git -C "$forest" archive "$forest_rev" src fpm-src tests/native/mc_reference_driver.for |
    tar -x -C "$work/forest"

cd "$work/rust"
export CARGO_TARGET_DIR="$work/target"
bin="$CARGO_TARGET_DIR/release/wepp-forest-rs"
case_dir=examples/run-files
cargo build --release --locked
"$bin" hillslopes "$case_dir/output" "$case_dir/p1.run.toml"
"$bin" pass-boundary "$case_dir/pw0.run.toml" > "$work/pass.csv"
"$bin" watershed "$case_dir/pw0.run.toml" "$case_dir/output" --threads 1

# Observe the exact REAL source and storage operands in the scratch tree only.
python3 - <<'PY'
from pathlib import Path
path = Path("src/channel.rs")
source = path.read_text()
anchor = "        self.nodes = nodes;"
assert source.count(anchor) == 1
trace = """
        eprintln!("OUT {:?}", out);
        let hours = h[2].hourly.as_deref().copied().unwrap_or_default();
        eprintln!("GL {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
            h[2].surface, h[2].lateral, local, loss, hours[0], hours[1],
            hours[2..].iter().sum::<f32>(), top[0], top[6], top[7], top[13],
            top[N], side[0], side[N], initial, self.storage, volume);
"""
source = source.replace(anchor, trace + anchor)
anchor = "        self.storage = accept_mc4_outlet"
assert source.count(anchor) == 1
raw = """
        if start == 0 {
            assert_eq!(n, 1);
            eprintln!("RAW {} {} {} {} {} {}", tk, cx, out[6], out[7], out[12], out[13]);
        }
"""
path.write_text(source.replace(anchor, raw + anchor))
PY
cargo build --release --locked
"$bin" watershed "$case_dir/pw0.run.toml" "$work/observed" --threads 1 2>"$work/trace"
for report in sediment_budget.csv sediment_steps.csv bed_storage.csv; do
    cmp "$case_dir/output/$report" "$work/observed/$report"
done
cp "$case_dir/output/sediment_budget.csv" "$work/budget.csv"

cp "$case_dir/output/H1.hbp" "$work"
cd "$work/forest"
if [[ ${2:-parent} == corrected ]]; then
    gfortran -fcheck=all fpm-src/{wepp_calendar,hillslope_binary_pass_writer,hillslope_binary_pass_reader}.f90 \
        "$pkg/read_hourly.f90" -lz -o "$work/read_hourly"
fi
# Reuse the COMMON declarations from Forest's native MC4 test.
sed -n '/^      include /p; /integer pcase,pday/q' tests/native/mc_reference_driver.for > common.inc
gfortran -O2 -fno-align-commons -mcmodel=medium -ffixed-form -ffixed-line-length-72 \
    -finit-local-zero -ffpe-trap=invalid,zero,overflow -I. -Isrc "$pkg/route.for" \
    src/{wshchr,wshcqi,chrstate,chrqin,mixpass,eqroot,mann,wepp_observe}.for \
    -no-pie -o "$work/route"
cd "$work"
python3 "$pkg/check.py"
