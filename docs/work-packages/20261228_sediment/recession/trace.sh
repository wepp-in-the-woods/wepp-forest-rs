#!/usr/bin/env bash
# Manual, isolated instrumentation on the GW7 scratch source.
set -euo pipefail
a=docs/work-packages/20261228_sediment/recession
x=$(realpath "${1:?GW7 scratch tree}")
z=$(realpath "${2:?original outlet working directory}")
storage=$(realpath "${3:?storage results directory}")
r=$(realpath "${4:?empty diagnostic directory}")
mkdir "$r/code"
cp -a "$x"/code/{src,examples,third_party,Cargo.toml,Cargo.lock,README.md,docs,tools,diagnostics,tests} "$r/code/"
patch -d "$r/code" -p1 < "$a/source.patch"
(cd "$r/code" && cargo build --locked --release -j 4)
.venv/bin/python -B "$a/replay.py" "$z" "$storage" "$r"
