#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
SCRATCH="${1:-/Users/roger/.gemini/antigravity/scratch/cedar-hsb}"
WORKERS="${2:-8}"
PY="${PYTHON:-/opt/homebrew/anaconda3/bin/python3}"

cargo build --manifest-path "$REPO/Cargo.toml" --release --locked
"$PY" "$HERE/run.py" --binary "$REPO/target/release/wepp-forest-rs" --base-runs "$SCRATCH/map/runs" --scratch "$SCRATCH" --workers "$WORKERS" --mode full
"$PY" "$HERE/run.py" --binary "$REPO/target/release/wepp-forest-rs" --base-runs "$SCRATCH/map/runs" --scratch "$SCRATCH" --workers "$WORKERS" --mode d6-full
"$PY" "$HERE/analyze.py" --scratch "$SCRATCH" --workers "$WORKERS"
"$PY" "$HERE/report.py"
"$PY" "$HERE/verify.py"
