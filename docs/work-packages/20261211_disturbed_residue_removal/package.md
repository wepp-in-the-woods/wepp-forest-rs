# Residue removal with disturbance debits older buried dry matter

**Closed.** At `947f5e8926dfb0669c2a27f1b48a9b5b67444436`, the first affected production call is DECOMP on OFE 1, simulation year 1, Julian day 305. An operation set to remove 50% of flat residue also removes 0.032805979 kg/m² (328.06 kg/ha) from the older buried cohort. All residue incorporation intensities in this test are zero. The surface removal is already fully accounted for.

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

On the baseline, Rust `dfbbab03d64a9e5f80ed1f7ff49e52c3b9b389b0` rejects the treatment with `unsupported residue management code 13 on day 305`. Reproduce with a locked release build and `target/release/wepp-forest-rs run "$scratch/decks/13/runs/p2.run"`.

## Verified repair

Forest fix `c00591382` landed on the remote default branch at `67096e7c19164fe97ec243251838185fad00b65c`. Code 13 now exports the requested fraction, flattens standing material into the newest cohort, then computes incorporation from the retained ridge and rill stocks of each cohort. The buried increment is the area-weighted decrease in retained surface mass. Code 11 performs the export alone. The native work-package includes the inputs and a 36-case production-routine probe covering one to three cohorts, zero to full export, and unequal spatial intensities. [Forest work-package](https://github.com/wepp-in-the-woods/wepp-forest/blob/67096e7c19164fe97ec243251838185fad00b65c/docs/work-packages/20261211_disturbed_residue_removal/package.md)

The Rust continuous driver now supports both operations in management versions 98.3 and later. Its focused regression uses independent cover-to-mass calculations to check the standing remainder and each cohort's ridge, rill and buried mass. The release executable matches native first-event standing, total flat and total buried stocks within 0.000001 kg/m² on all three decks.

With zero incorporation both models keep the older buried pool intact. The Rust traces report 0.15870032 kg/m² standing, 0.7427671 kg/m² flat and 0.62850225 kg/m² buried at the first event. With moldboard intensities they report 0.00007166023 kg/m² standing, 0.020791393 kg/m² flat and 1.50910664 kg/m² buried. The native cohort budget closes within 0.00000003 kg/m² on both operation dates.

| Total runoff over 730 OFE/year/day rows (mm) | Native parent | Native repair | Rust repair |
| --- | ---: | ---: | ---: |
| Code 11, zero intensities | 0 | 0 | 0 |
| Code 13, zero intensities | 0 | 0 | 0 |
| Code 13, moldboard intensities | 0 | 35.4438778 | 35.4233019 |

The largest parent-to-repair daily runoff change is +13.83952 mm on OFE 1, year 2/day 361 in the moldboard case. The largest daily Rust–Forest difference there is 0.017561 mm on year 2/day 1 (10.405149 mm in Rust, 10.42271 mm in Forest). The zero-intensity Rust daily outputs agree between codes 11 and 13.

To verify, repeat the archive and trace build above at Forest `67096e7c1`. Then run the following in the Rust checkout. The script stages all three decks in a new directory, verifies the native stock balances, checks the Rust event stocks against Forest and verifies all Rust daily keys.

~~~sh
cargo test --workspace --locked
cargo build --release --locked
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" "$scratch/verified" --rust-binary target/release/wepp-forest-rs
~~~

**Maintenance.** Retain the zero-intensity comparison and the nonzero-intensity rotation alongside the cohort-level regressions.
