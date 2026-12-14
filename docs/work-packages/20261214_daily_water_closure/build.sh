#!/usr/bin/env bash
# Supply a Forest clone and a fresh work directory. Build only in scratch.
set -euo pipefail
forest=$(realpath "$1")
mkdir "$2"
work=$(realpath "$2")
pkg=$(dirname "$(realpath "$0")")
export TMPDIR="$work"
build() {
    local dir="$work/$1"
    mkdir -p "$dir"
    git -C "$forest" archive "$2" "${@:3}" | tar -x -C "$dir"
    if [[ $1 != clean/* ]]; then
        python3 -B "$pkg/trace.py" "$dir/src"
    fi
    make -C "$dir/src" -B wepp_hill > "$dir/build.log" 2>&1
}
parent=522319df24a55be2165d30ac6bfe10a52636af41
fix=4213306872bb84ae3ff1f3cefe355776e41dcb9a
pids=()
build old dac3c950d8b16cc73774bf5ce2e7e11f80baac70 src & pids+=("$!")
build forest 076cfc22597e92e5ba6fd8151b5cc6797dfd05ba src fpm-src & pids+=("$!")
for prefix in "" clean/; do
    build "${prefix}parent" "$parent" src fpm-src & pids+=("$!")
    build "${prefix}fix" "$fix" src fpm-src & pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
