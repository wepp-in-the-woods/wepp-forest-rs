#!/usr/bin/env bash
# Patch only a pinned archive, never the production tree.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
dest=$(realpath "$1")/$2
mkdir "$dest"
mkdir -p "$dest/tree/target"
git archive 00d00f17b803cbde9b716f21ecf1fa5ab5f79e06 \
    Cargo.toml Cargo.lock src third_party docs tests examples | tar -xC "$dest/tree"
cp -a target/release "$dest/tree/target/"
(
    cd "$dest/tree"
    git apply "$here/$2.patch"
    cargo build --offline --locked --release -j 8
)
cp "$dest/tree/target/release/wepp-forest-rs" "$dest/model"
sha256sum "$dest/model"
