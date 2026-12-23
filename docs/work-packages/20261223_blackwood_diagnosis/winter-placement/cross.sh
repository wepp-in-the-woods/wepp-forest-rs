#!/usr/bin/env bash
# Reuse each complete set of passes under the other channel clock.
set -euo pipefail
trial=$(realpath "$1")
control=$(realpath "$2")
route() {
    local target=$1 model=$2 source=$3
    mkdir "$target"
    cd "$target"
    sha256sum "$model" | cut -d ' ' -f1 > model.sha256
    test "$(find "$source/output" -name '*.hbp' | wc -l)" -eq 601
    cp -r "$source/runs" runs
    ln -s "$source/output" output
    /usr/bin/time -v "$model" watershed runs/width.toml out --threads 15 \
        --pass-memory-mib 4096 >route.log 2>&1
}
case "$3" in
    channels) route "$trial/full/channels" "$trial/full/model" "$control/full/standard" ;;
    hills) route "$trial/full/hills" "$control/full/model" "$trial/full/standard" ;;
    *) exit 2 ;;
esac
