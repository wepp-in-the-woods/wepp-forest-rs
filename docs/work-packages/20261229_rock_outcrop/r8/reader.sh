#!/bin/bash
# Use the exact library paths Cargo resolved, even on a host with stale artifacts.
set -eu
out=$(realpath "$1")
archive=$(realpath "$2")
here=$(realpath "$(dirname "$0")")
cargo build --locked --release --message-format=json >"$out/build.json"
python3 - "$out" <<'PY'
from pathlib import Path
import sys,json
out=Path(sys.argv[1])
tree=out/'reader/code'
release=tree/'target/release'
deps=release/'deps'
deps.mkdir(parents=True)
(tree/'src').symlink_to(Path('src').resolve())
(release/'libwepp_forest_rs.rlib').symlink_to(Path('target/release/libwepp_forest_rs.rlib').resolve())
for line in (out/'build.json').read_text().splitlines():
    for f in json.loads(line).get('filenames',[]):
        p=Path(f)
        if p.suffix in ['.rlib','.so'] and 'deps' in p.parts:
            (deps/p.name).symlink_to(p)
PY
deps="$out/reader/code/target/release/deps"
rlibs=("$deps"/libwepp_forest_input_contract-*.rlib)
rustc --edition=2024 -O -L "dependency=$deps" --extern "openwepp_input_contract=${rlibs[0]}" "$here/verify.rs" -o "$out/verify"
bash "$here/../r4d/verify_days.sh" "$archive" "$out/reader"
