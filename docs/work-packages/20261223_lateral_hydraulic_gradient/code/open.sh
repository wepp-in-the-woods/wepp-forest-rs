set -euo pipefail
o=/workdir/openWEPP
for rev in 6a5da664d ce22bcd; do
 s=open-$rev
 mkdir -p "$s"
 if [[ $rev == 6a5da664d ]]; then git -C "$o" archive "$rev" docs/work-packages/20260817-c3-woody-v3-v5-oracle-reconciliation-001/artifacts/v9 |tar -x -C "$s"; fi
 git -C "$o" archive "$rev" Cargo.toml Cargo.lock src crates "tests/integration/*.rs" tests/fixtures | tar -x -C "$s"
 cat code/open.rs >> "$s/crates/openwepp-hillslope-orchestrator/src/direct_runtime/subsurface.rs"
 (cd "$s"; cargo test --locked -p openwepp-hillslope-orchestrator --lib gradient_donor_audit -- --nocapture) >raw/open-$rev.log 2>&1
 grep OPEN, raw/open-$rev.log >results/open-$rev.txt
done
