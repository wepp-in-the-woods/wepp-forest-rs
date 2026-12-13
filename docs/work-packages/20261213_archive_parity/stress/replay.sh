#!/usr/bin/env bash
# Run from the Rust root. All substitutions are confined to fresh archives.
set -euo pipefail
pkg=$(cd "$(dirname "$0")" && pwd)
work=$(realpath -m "${1:?provide a fresh directory}")
forest=$(realpath "${2:?provide a Forest clone}")
wq=$(realpath "${3:?provide a WEPP-WQ clone}")
shift 3
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
unset WQ_RESEARCH_REV CARGO_TARGET_DIR
mkdir "$work"
mkdir "$work/forest" "$work/port"
git -C "$forest" archive a18d67db0b561fe61ea03df2c2393e4594fc100f src fpm-src tools | tar -xC "$work/forest"
git archive b64f9a106062a4d466eae7807f4c1b76fc522a78 Cargo.toml Cargo.lock src examples third_party | tar -xC "$work/port"
(
    cd "$work/port"
    cargo build --locked --release
    cp target/release/wepp-forest-rs ../rust
    patch --fuzz=0 -p1 <"$pkg/rust.diff"
    cargo build --locked --release
    cp target/release/wepp-forest-rs ../forced
) >"$work/cargo.log" 2>&1 &
build=$!
(
    cd "$work/forest"
    bash tools/build_wepp_wq_library.sh "$wq" "$work/lib"
    cd src
    compile() {
        make -j8 FC="$FC" LINKER="$FC" WQ_LIBDIR="$work/lib" "$1"
    }
    compile wepp
    compile wepp_hill
    cp wepp_hill "$work/native"
    patch --fuzz=0 -p2 <"$pkg/forest.diff"
    compile wepp_hill
) >"$work/build.log" 2>&1
wait "$build"
(cd "$work/port" && bash "$pkg/probe.sh" "$work/lib")
python3 -B "$pkg/../stress.py" "$work/results" "$work/native" "$work/rust" \
    "$work/forest/src/wepp_hill" "$work/forced" "$@"
if [[ $# == 0 ]]; then
    cmp "$pkg/metrics.csv" "$work/results/metrics.csv"
fi
