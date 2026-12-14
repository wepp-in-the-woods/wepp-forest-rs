#!/usr/bin/env bash
# From the Rust root, supply a Forest clone, a new scratch path and optionally PYTHON.
set -euo pipefail
forest=$(realpath "$1")
mkdir "$2"
work=$(realpath "$2")
pkg=$(dirname "$(realpath "$0")")
export TMPDIR="$work"
cargo build --release --locked
git -C "$forest" archive dac3c950d8b16cc73774bf5ce2e7e11f80baac70 \
  release/wepp_260430 release/wepp_260430_hill | tar -x -C "$work"
(cd "$work" && sha256sum -c <<'HASHES'
b11c94d8ba19deb941e4221977c4ec3437f41f612a2b816beacaca1b15563292  release/wepp_260430
3b2fdd2b7a9e264b84f1e7b161dfb0730d49d3cb652218139efeb3ba17d7a160  release/wepp_260430_hill
HASHES
)
build() {
    local dir="$work/$1"
    mkdir "$dir"
    git -C "$forest" archive "$2" src fpm-src | tar -x -C "$dir"
    make -C "$dir/src" -B wepp_hill > "$dir/build.log" 2>&1
}
pids=()
build forest 076cfc22597e92e5ba6fd8151b5cc6797dfd05ba & pids+=("$!")
build freeze_parent a18d67db0b561fe61ea03df2c2393e4594fc100f & pids+=("$!")
build freeze 61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e & pids+=("$!")
build peak_parent a2fea4ce30fa6e0f1b2bc32da80dff42cb60a31e & pids+=("$!")
build peak 79b90e26e50f97298817ded290939915d37f8205 & pids+=("$!")
for pid in "${pids[@]}"; do wait "$pid"; done
"${PYTHON:-python3}" -B "$pkg/study.py" "$work"
