#!/usr/bin/env bash
# Recreate the GW7a research executable outside the checkout.
set -euo pipefail
repo=$PWD
w=$(realpath "${1:?fresh scratch directory}")
p="$repo/docs/work-packages/20261228_groundwater"
mkdir "$w/code"
git archive a800d3e425b089553c83e9bc9be68e38abb651e4 Cargo.lock Cargo.toml src third_party examples | tar -x -C "$w/code"
cd "$w/code"
for path in docs tests README.md tools diagnostics; do ln -s "$repo/$path" "$path"; done
git apply "$p/gw5/writer.patch"
cp "$p/gw5/projection.rs" src/continuous/parquet/
git apply "$p/gw6/connect.patch"
cp "$p/gw6"/{connected,groundwater_reports,groundwater_restart}.rs src/
git apply "$p/gw7/staged.patch"
git apply "$p/gw7a/deep.patch"
cargo fmt --all --check
cargo build --locked --release
cargo test --workspace --locked
