#!/usr/bin/env bash
set -euo pipefail
root=$1
rev=79a14fcfcb8f61d08269d4b95d535eaa257c793a
mkdir -p tree
git -C "$root" archive "$rev" src Cargo.toml Cargo.lock third_party examples | tar -x -C tree
cp tree/src/continuous/soil.rs original.rs
python3 - <<'PY'
from pathlib import Path
path=Path('tree/src/continuous/soil.rs')
src=path.read_text()
needle='let sep = (86400. * fx * k).min(vv) / if hourly { 24. } else { 1. };'
assert src.count(needle)==1
path.write_text(src.replace(needle,'''let sep = if hourly && !bottom {
                (3600. * fx * k).min(vv)
            } else {
                (86400. * fx * k).min(vv) / if hourly { 24. } else { 1. }
            };'''))
PY
diff -u original.rs tree/src/continuous/soil.rs >results/change.diff || test $? = 1
(cd tree && cargo build --release --locked -j 20)
for ratio in 10 25; do
 mkdir -p C$ratio/full
 cp tree/target/release/wepp-forest-rs C$ratio/full/model
done
