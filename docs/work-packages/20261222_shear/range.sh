#!/usr/bin/env bash
# Exercise the extrapolation boundary only in a scratch archive.
set -euo pipefail
w=$(realpath "$1")
prior=$(realpath "$2")
site=$(realpath "$3")
rev=$4
mkdir "$w/range"
git archive "$rev" Cargo.toml Cargo.lock src third_party docs tests examples | tar -xC "$w/range"
mkdir -p "$w/range/target"
cp -r target/release "$w/range/target/release"
sed -i '/^pub fn shield(reyn: f64) -> f64 {/a\    assert!(reyn <= 1000., "above table: {reyn}");' "$w/range/src/yalin.rs"
grep -F 'assert!(reyn <= 1000.' "$w/range/src/yalin.rs"
(cd "$w/range" && cargo build --release --offline --locked -j 10)
bin="$w/range/target/release/wepp-forest-rs"
"$bin" watershed "$site/ws.toml" "$w/range/net" --threads 8
diff -qr "$site/1" "$w/range/net"
.venv/bin/python -B - "$prior" "$w/range" "$bin" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0, "docs/work-packages/20261222_controls")
from controls import series
from subprocess import run
prior, root, binary = map(Path, sys.argv[1:])
series(prior, root, "clean", binary)
for deck in (root / "clean").iterdir():
    run(["diff", "-qr", root.parent / "shared/clean" / deck.name / "out", deck / "out"], check=True)
PY
