#!/usr/bin/env bash
# Supply a Forest clone and a new scratch directory.
set -euo pipefail
forest=$(realpath "$1")
mkdir "$2"
work=$(realpath "$2")
pkg=$(dirname "$(realpath "$0")")
export TMPDIR="$work"
old=dac3c950d8b16cc73774bf5ce2e7e11f80baac70
current=076cfc22597e92e5ba6fd8151b5cc6797dfd05ba
git -C "$forest" archive "$old" release/wepp_260430 | tar -x -C "$work"
build() {
    local dir="$work/$1"
    mkdir -p "$dir"
    git -C "$forest" archive "$2" "${@:3}" | tar -x -C "$dir"
    if [[ $1 == trace/* ]]; then
        python3 -B "$pkg/../20261214_daily_water_closure/trace.py" "$dir/src"
    fi
    make -C "$dir/src" -B wepp_hill > "$dir/build.log" 2>&1
}
pids=()
build trace/old "$old" src & pids+=("$!")
build trace/forest "$current" src fpm-src & pids+=("$!")
build forest "$current" src fpm-src & pids+=("$!")
for pair in parent:9bcf1004893393a006dc737eeb196ae15f478291 donor:adac8996a6384dfd2a3f421870d41e504868d8fd; do
    for prefix in "" trace/; do
        build "${prefix}${pair%:*}" "${pair#*:}" src fpm-src & pids+=("$!")
    done
done
cargo build --release --locked
for pid in "${pids[@]}"; do wait "$pid"; done
