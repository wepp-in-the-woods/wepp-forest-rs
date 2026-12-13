# Hillslope water quality baseline

## Decision

Close the microbial investigation here. Use the [coupled profile](../../../examples/wq/coupled.toml)
as the starting point for Rust surface runs. Existing manifests retain their behavior.
Soil and surface use the same mineral credits, retention and donor limits. Cover
loss drives supply, microbes consume ammonium then nitrate, and opening biomass
turns over with activity. Burial moves loose material into the soil. Crop returns
carry the plant's actual N. Keep the current event order. No new microbial pools,
delays or fitted competition rules are needed for this scope.

The profile makes the existing soil defaults explicit. For initial or externally
added residue it retains 44% C and 0.15% N by dry mass. Replace those assumptions
with site data where possible. The fast shares (39% C, 71% N) come from the
[Coppens oilseed rape fractions](../20261212_surface_residue/package.md).
The selected turnover of 0.022/day is one admissible fit conditional on the
column decomposition history. Those values provide a reproducible sensitivity
case across crops. They have no independent calibration for wheat or silage.
One composition applies across the run. Turnover C remains unresolved.
Neither carbon file measures total ecosystem respiration or transported C.

Use the [calibration guide](../20261212_coupled_calibration/package.md).
Check mass closure, donor bounds and management order first. Compare treatment
direction, timing of depletion and recovery, seasonal totals and magnitude.
Report how often comparable observed N and C values fall within ±50%, with
counts and systematic misses. Aim for most observations within that range.
Keep individual dates diagnostic. The following model comparisons cannot
establish that field target.

## Agricultural controls

Period totals and largest absolute daily change for OFE 1 in kg N/ha.
Each pair gives proportional release followed by the profile. Dates use
calendar year and Julian day from the deck. Immobilization includes soil
and surface. Rows are rounded from double precision.

| History | Harvest totals | Largest harvest change and day | Immobilization totals | Largest immobilization change and day |
| --- | --- | --- | --- | --- |
| Annual 2005–07 | 17.147 → 12.798 | 1.854 on 2006/227 | 32.338 → 43.549 | 1.150 on 2007/66 |
| Silage 2005–07 | 15.940 → 12.008 | 1.635 on 2006/227 | 32.530 → 44.248 | 1.006 on 2007/66 |
| Indian Head pesticide 2017 | 38.015 → 36.208 | 1.806 on 2017/241 | 55.782 → 96.377 | 0.790 on 2017/85 |
| Multi 2000–02, all three OFEs | 0 → 0 | 0 | 0 → 0 | 0 |
| Pullman years 1–30 | 2586.708 → 2347.575 | 30.166 on 17/227 | 3317.302 → 4240.191 | 1.815 on 25/44 |
| Wilke 2023–24 | 49.382 → 49.382 | 0 | 57.128 → 90.035 | 0.910 on 2023/42 |

The explicit profile and prior experimental settings produced identical daily,
nutrient, incorporated C and surface files against Rust eb5a1278. The maximum
absolute surface residual was 3.64e-12 kg/ha. All 22 legacy histories matched
the prior daily and ledger files byte for byte. The separate wheat calibration
replay passed. Workspace tests passed (282), plus the ignored paired agricultural
sediment test with staged inputs.

## Forest preparation

Prepared [forest_wq_surface.f90](forest_wq_surface.f90) for the local Forest
research revision d636f4e43c2ac2eb9993b7c80d25e957a4d5d393 with WEPP-WQ
f2a99bf7906db066763f27a8f0bbb65ce84750c3. It calls that revision's
`coupled_supply`. The default Forest revision 86924d1f lacks this prerequisite.
No Forest branch was changed.

The [comparison](check_forest.py) instruments a scratch Rust release. It drives
the [Fortran test program](driver.f90) with opening topsoil N, activity and
ordered physical events. Surface stocks persist independently by OFE. For all
17,531 OFE-days, all 28 surface quantities from opening through closing agreed
exactly at CSV precision (17 significant digits), hence zero daily and cumulative
differences. Post-exchange nitrate, ammonium and active N passed 1e-12 scaled
tolerance. The test uses default soil kinetics. It supplies the Rust forcing
each day and cannot test native Forest event capture or cumulative soil feedback.

Next for Forest, bring in the research prerequisites and validate the optional
surface parameters before constructing one litter state per OFE. Initialize from
standing plus flat cover in kg dry matter/ha. Record decay, removal, additions
and burial in physical order. Credit buried N by layer and convert buried C
to soil dry equivalents at 44% C. Exchange once after temperature update and
before crop uptake. Redirect the shoot N credit in `return_roots` from fresh
soil to litter, retaining root allocation and P accounting. Carry the surface
stocks in the balance and check [the Rust ledger identities](../20261212_surface_implementation/package.md)
before enabling native full-history comparisons.

## Reproduction

Use a clean temporary directory, a Forest repository containing deck revision
4c46152ccd91a7de8a55fc417b9dbc20814c527e, the local research checkout above,
and a release executable built from Rust eb5a1278 as PARENT. NATIVE is the
default Forest hillslope executable.

```sh
cargo test --workspace --locked
cargo build --release --locked
python3 tools/replay_surface.py "$FOREST" "$TMP/ag" --baseline "$PARENT" --washington
python3 tools/replay_wq.py "$FOREST" "$TMP/legacy" --native "$NATIVE" --washington
python3 tools/replay_coupled_decks.py "$FOREST" "$TMP/wheat" --calibration docs/work-packages/20261212_coupled_calibration/wheat.toml
bash "$RESEARCH/tools/build_wepp_wq_library.sh" "$WEPP_WQ" "$TMP/lib"
python3 docs/work-packages/20261212_wq_baseline/check_forest.py "$TMP/lib" "$TMP/ag" "$TMP/check"
```
