# Residue removal with disturbance debits older buried dry matter

**Confirmed Forest defect.** At `947f5e8926dfb0669c2a27f1b48a9b5b67444436`, the first affected production call is DECOMP on OFE 1, simulation year 1, Julian day 305. An operation set to remove 50% of flat residue also removes 0.032805979 kg/m² (328.06 kg/ha) from the older buried cohort. All residue incorporation intensities in this test are zero. The surface removal is already fully accounted for.

## Controlled rotation

Replay the archived corn/soybean fall moldboard management and donor deck from year 1/day 1. Preserve the soil, climate, sidecars, hourly water balance, planting and harvest dates, and all prior operations. Replace the day-305 implement with a 50% flat-residue removal. Set the fragile and non-fragile residue intensities for both ridge and rill to zero. The two decks differ only in the operation code: 11 (without disturbance) or 13 (with disturbance). Trace stocks immediately before and after the operation, inside the production routine.

| OFE 1, year 1/day 305, kg/m² | Entering both runs | After code 11 | After code 13 |
| --- | ---: | ---: | ---: |
| Standing | 0.158700317 | 0.158700317 | 0.158700317 |
| Newest flat | 1.41992223 | 0.709961116 | 0.709961116 |
| Older flat | 0.0656119138 | 0.0328059569 | 0.0328059569 |
| Newest buried | 0.00000999999975 | 0.00000999999975 | 0.0000100135803 |
| Older buried | 0.628492236 | 0.628492236 | 0.595686257 |

Removing half the flat stock accounts for approximately 0.74276707 kg/m² of dry-matter export. With zero incorporation and no change in standing stock, the buried pools should remain constant across this operation. The code-11 control satisfies that check. The discrepancy recurs in the three-cohort second year. Both runs report 0 mm cumulative runoff, with a maximum daily difference of 0 mm across 730 matched OFE/year/day WAT rows. The discriminator for this defect is the residue stock.

DECOMP's removal branch updates the surface stocks directly. Later, for code 13, it updates buried mass with `SMRM + RMOGY - RMOGT`. This path assigns RMOGY only for slot 1, then reads it for every active slot. The older values have no defined pre-removal baseline for the current operation. The measured numbers above are from the system GNU Fortran makefile build; reproductions should check conservation independently of the exact value of the unassigned slot.

## Reproduce

From the Rust checkout with a sibling Forest clone:

~~~sh
pkg=docs/work-packages/20261211_disturbed_residue_removal
scratch=$(mktemp -d)
git -C ../wepp-forest archive 947f5e892 src fpm-src | tar -x -C "$scratch"
patch -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" "$scratch/decks"
~~~

The script stages all inputs from the committed agricultural management archive, runs both complete decks and checks the first event's identical entering stocks. It verifies the surface debit and exits unsuccessfully when the buried stock changes. The trace observes production stocks without reading the unassigned local values.

Rust `dfbbab03d64a9e5f80ed1f7ff49e52c3b9b389b0` rejects the treatment with `unsupported residue management code 13 on day 305`. Reproduce with a locked release build and `target/release/wepp-forest-rs run "$scratch/decks/13/runs/p2.run"`.

**Next action.** On repair authorization, verify the exported, flattened and buried amounts independently, including zero and nonzero disturbance intensities and multiple cohorts.
