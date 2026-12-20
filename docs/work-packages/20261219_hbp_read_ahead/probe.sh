#!/usr/bin/env bash
# From the repository root after building a release target.
set -euo pipefail
pkg=docs/work-packages/20261219_hbp_read_ahead
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
deps=${1:-target/release/deps}
# The measurement programs use the private reference packer as their oracle.
for module in pass_boundary pass_store; do
    git show "1eb036e0b3c96660ce679a2ce55ee5a144285773:src/$module.rs" > "$work/$module.rs"
done
cp "$pkg/sparse.rs" "$work/"
echo '#[path = "sparse.rs"] pub mod sparse;' >> "$work/pass_store.rs"
cat > "$work/main.rs" <<'RS'
mod channel {pub use wepp_forest_rs::runfile::SedimentMode;}
mod pass_boundary;
mod pass_store;
#[cfg(admission)]
fn main() { pass_store::sparse::admission::run(); }
#[cfg(not(any(scale,admission)))]
fn main() { pass_store::sparse::run(); }
#[cfg(scale)]
fn main() { pass_store::sparse::scale::run(); }
RS
args=()
for name in wepp_forest_rs wepp_forest_input_contract zerocopy rayon tempfile sha2; do
    files=("$deps"/lib"$name"-*.rlib)
    if [[ ${#files[@]} != 1 || ! -f ${files[0]} ]]; then
        echo "Expected one $name rlib in $deps. Use a fresh release target." >&2
        exit 1
    fi
    args+=(--extern "${name/wepp_forest_input_contract/openwepp_input_contract}=${files[0]}")
done
case ${3:-eager} in
    admission)
        cp "$pkg/admission.rs" "$work"
        echo '#[path = "admission.rs"] pub mod admission;' >> "$work/sparse.rs"
        args+=(--cfg admission)
        ;;
    scale)
        cp "$pkg/scale.rs" "$work"
        echo '#[path = "scale.rs"] pub mod scale;' >> "$work/sparse.rs"
        args+=(--cfg scale)
        lib=("$deps"/libcrc32c-*.rlib)
        [[ ${#lib[@]} == 1 ]]
        args+=(--extern "crc32c=${lib[0]}")
        ;;
    replay) args+=(--cfg replay) ;;
    annual) args+=(--cfg annual) ;;
    eager) ;;
    *) exit 2 ;;
esac
rustc --edition 2024 -O -A dead_code "$work/main.rs" -L "dependency=$deps" "${args[@]}" -o "$work/sparse"
cp "$work/sparse" "${2:?supply a probe output path}"
