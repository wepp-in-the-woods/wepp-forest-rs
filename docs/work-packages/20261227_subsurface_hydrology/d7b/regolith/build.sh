#!/bin/bash
# From Forest-RS root. Only the new scratch directories receive build products.
set -euo pipefail
D=$PWD/docs/work-packages/20261227_subsurface_hydrology/d7b/regolith
R=$(realpath "$1")
mkdir "$R/forest" "$R/usgs"
git -C "$2" archive 0a3e2a4f4fe06115c167cd59ba8332817777bc1e | tar -xf - -C "$R/usgs"
make -C "$R/usgs/src"
cp "$R/usgs/src/regolith" "$R/original"
bash "$D/precision.sh" "$R"
git archive ae3db413 Cargo.toml Cargo.lock src third_party examples docs/run-files tests/fixtures \
  docs/work-packages/{20261212_alfalfa_frost,20261212_tile_inlet,20261213_hourly_tile,20261213_sediment_precision} | tar -xf - -C "$R/forest"
ln -s "$(realpath "$3")" "$R/forest/archive"
cat "$D/profiles.rs" >> "$R/forest/src/continuous/soil.rs"
(cd "$R/forest" && cargo test --locked --lib regolith_limits)
