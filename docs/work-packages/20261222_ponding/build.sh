#!/usr/bin/env bash
# Build the three diagnostic variants outside the checkout.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
root=$(realpath "$1")
pin=435c0f6bccba380d01f7331d7a1d62c15ab35ec3
for variant in count last shadow; do
    dest="$root/$variant"
    mkdir "$dest"
    git archive "$pin" Cargo.toml Cargo.lock src third_party docs tests examples |
        tar -xC "$dest"
    mkdir "$dest/target"
    cp -a target/release "$dest/target/"
    (
        cd "$dest"
        if [[ $variant == shadow ]]; then
            git apply "$here/last.patch"
        fi
        git apply "$here/$variant.patch"
        cargo build --release --offline --locked
        cp target/release/wepp-forest-rs model
        sha256sum model
    )
done
# Rebuild the trial with the existing independent water and sediment probes.
(
    export GIT_INDEX_FILE="$root/index"
    git read-tree "$pin"
    git apply --cached "$here/last.patch"
    git write-tree > "$root/tree-pin"
)
