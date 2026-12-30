#!/bin/bash
set -eu
here=$(dirname "$0")
cargo build --release --locked --offline --message-format=json > "$U/build.json"
dep=$(python3 -c 'import json,sys
(p,)=[f for line in sys.stdin for f in json.loads(line).get("filenames",[]) if "libwepp_forest_input_contract-" in f and f.endswith(".rlib")]
print(p)' < "$U/build.json")
rustc --edition=2024 -O -L dependency=target/release/deps --extern openwepp_input_contract="$dep" "$here/flux.rs" -o "$U/flux"
rustc --edition=2024 -O -L dependency=target/release/deps --extern wepp_forest_rs=target/release/libwepp_forest_rs.rlib "$here/../r10ab/read.rs" -o "$U/read"
