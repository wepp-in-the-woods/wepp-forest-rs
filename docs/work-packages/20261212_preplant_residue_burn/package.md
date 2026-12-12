# Scheduled preplant burn leaves carryover residue intact

**Confirmed Forest defect.** At Forest `1f08c29e1ec50c2da42194d01b4a4cbf4e110866`, DECOMP requires the burn date to fall on or after the active phase's harvest date before it applies the scheduled burn fractions. This excludes a spring burn of residue left over from the preceding year's crop. INFILE accepts the management and the simulation completes.

## First reproducible input and invariant

Start the archived two-year corn/soybean fall moldboard rotation at year 1/day 1. Corn is harvested on day 288 of year 1. Soybean planting and harvest are scheduled for days 130 and 288 of year 2. Change only the second annual scenario from no residue management to operation 2, burning. Set the year-2 burn to day 100 and specify both consumed fractions as 1. Keep the soil, climate, PMET, groundwater, UI/TC, hourly water balance and preceding operations. No live soybean is present on day 100.

On the scheduled day each aboveground stock should exit the burn at its entering mass times one minus its specified fraction. The buried stock should be preserved. At OFE 1, the trace below brackets the burn branch after natural flattening and before any same-day tillage. Both 0% and 100% runs enter with identical stocks and the expected fractions.

| Year 2, day 100, kg/m² | Entering | Expected exit, 100% | Forest exit, 100% |
| --- | ---: | ---: | ---: |
| Standing | 0.0000135631753 | 0 | 0.0000135631753 |
| Flat, all active cohorts | 0.0216358919 | 0 | 0.0216358919 |
| Buried, all active cohorts | 1.96033514 | 1.96033514 | 1.96033514 |

The skipped burn leaves 216.5 kg/ha of surface residue. A positive control changes the scheduled day to 289, immediately after soybean harvest. The 100% burn then reduces standing and flat stocks from 0.00521116005 and 0.284467041 kg/m² to zero and preserves 1.24898124 kg/m² buried. Each zero-fraction control preserves all three stocks.

Across 730 matched OFE/year/day WAT rows per pair, the spring 0% and 100% runs both produce 29.4061155 mm runoff and the largest daily difference is zero. The postharvest runs produce 29.4061155 and 29.9252428 mm respectively. Their largest daily difference is +0.33186 mm on year 2/day 361. WAT prints Q in scientific notation with seven fractional digits.

## Reproduce

From the Rust checkout with a sibling Forest clone containing the tested revision:

~~~sh
pkg=docs/work-packages/20261212_preplant_residue_burn
scratch=$(mktemp -d)
git -C ../wepp-forest archive 1f08c29e1 src fpm-src | tar -x -C "$scratch"
patch --fuzz=0 -d "$scratch" -p1 < "$pkg/trace.diff"
export PATH=/usr/bin:/bin:$PATH
make -C "$scratch/src" clean
make -C "$scratch/src" -j4 wepp_hill
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" "$scratch/decks"
~~~

The generator checks the two controls, reports the matched runoff results and exits with “Scheduled 100% residue burn left surface stock on day 100” on the affected revision.

Rust `3b14be610851f812ca040603efcde9ed53419404` produces no numeric burn result. With the two fractions on one record, its release executable rejects the Forest-valid deck with `MAN-E-001: invalid token for fbrnog: Manage`. Placing the two fractions on separate lines, which Forest also accepts with identical stocks, reaches the Rust runtime's “unsupported crop growth or management schedule” check. Reproduce with `cargo build --release --locked` and `target/release/wepp-forest-rs run "$scratch/decks/d100-f1/runs/p2.run"`.

**Next action on repair authorization.** Check the management-date rule for carryover surface stocks and isolate residue combustion from PTGRA's live-crop termination behavior. Retain the postharvest control and verify independent standing and flat fractions. Rust requires both parser and runtime coverage for the equivalent operation.
