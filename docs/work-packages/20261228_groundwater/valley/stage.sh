#!/usr/bin/env bash
# Run from the repository root. First recreate GW7a with ../gw7a/stage.sh.
set -euo pipefail
source_dir=$(realpath "${1:?GW7a scratch root}")/code
target=$(realpath "${2:?empty pilot directory}")
here=$PWD/docs/work-packages/20261228_groundwater/valley
mkdir "$target/code"
cp -a "$source_dir"/{Cargo.toml,Cargo.lock,src,third_party,examples} "$target/code/"
for path in docs tests README.md tools diagnostics; do ln -s "$PWD/$path" "$target/code/$path"; done
cd "$target/code"
git apply "$here/valley.patch"
cp "$here/valley.rs" src/
cargo fmt --all --check
cargo build --locked --release
