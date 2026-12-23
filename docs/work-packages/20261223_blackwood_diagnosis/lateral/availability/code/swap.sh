#!/usr/bin/env bash
set -euo pipefail
root=$1
cal=$2
cp "$cal/spring/full/distributed/runs/p572.sol" trace/p572-10.sol
cp "$cal/lateral/D25/full/distributed/runs/p572.sol" trace/p572-25.sol
mkdir -p swap
git -C "$root" archive 79a14fcf Cargo.toml Cargo.lock src third_party examples \
  docs/work-packages/20261212_alfalfa_frost docs/work-packages/20261212_tile_inlet \
  docs/work-packages/20261213_hourly_tile docs/work-packages/20261213_sediment_precision | tar -x -C swap
"$root/.venv/bin/python" -B - <<'PY'
from pathlib import Path
target=Path('swap/src/continuous/soil.rs')
source=Path('tree/src/continuous/soil.rs').read_text()
part=source[source.index('    fn percolate_step'):source.index('    // Forest 86924d1f WATBAL')]
target.write_text(target.read_text()+'\n#[cfg(test)]\nimpl Column {\n'+part.replace('fn percolate_step','fn percolate_interior')+'\n}\n'+Path('code/swap.rs').read_text())
PY
(cd swap && cargo test --locked --release --target-dir ../tree/target -j 4 --lib h572_hourly_swap)
