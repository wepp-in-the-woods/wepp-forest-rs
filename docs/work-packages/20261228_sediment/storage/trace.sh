#!/usr/bin/env bash
# Manual, isolated instrumentation on the GW7 scratch source.
set -euo pipefail
a=docs/work-packages/20261228_sediment/storage
x=$(realpath "${1:?GW7 scratch tree}")
z=$(realpath "${2:?original outlet working directory}")
r=$(realpath "${3:?new storage working directory}")
mkdir "$r/code"
cp -a "$x"/code/{src,examples,third_party,Cargo.toml,Cargo.lock,README.md,docs,tools,diagnostics,tests} "$r/code/"
patch -d "$r/code" -p1 < "$a/exposure.patch"
(cd "$r/code" && cargo build --locked --release -j 4)
.venv/bin/python -B "$a/channel.py" "$z" "$r/code/target/release/wepp-forest-rs" "$r" trace
