# Flat residue stock disagrees with its ridge and rill components after disturbed addition

**Closed.** On default commit `67096e7c19164fe97ec243251838185fad00b65c`, DECOMP operation 12 (residue addition with disturbance) assigns the added mass to the newest cohort. It then lowers the standing stock and adds the flattened amount to both spatial densities, RIGRM and RILRM. It leaves the cohort's aggregate flat density, RMOGT, at the addition amount. The invariant at the end of the operation is `RMOGT = w * RIGRM + (1 - w) * RILRM`, where `w` is the ridge area fraction. The two spatial densities are expressed per unit area of their respective surfaces.

## First event

Replay the archived corn/soybean fall moldboard rotation from OFE 1, year 1/day 1. Replace the scheduled day-305 moldboard operation with code 12, adding 0.1 kg/m² of type-1 corn residue. The treatment keeps the moldboard's original fragile and non-fragile residue intensities. The control sets only the four ridge/rill intensities to zero. Both retain the donor soil, climate, sidecars, hourly water balance and all preceding operations. The first failure occurs on year 1/day 305. The runs reach that operation with identical traced stocks.

| First event (kg/m²) | Entering | Zero-intensity control, after | Moldboard, after |
| --- | ---: | ---: | ---: |
| Standing | 0.158700317 | 0.158700317 | 0.00007166023 |
| Newest flat, aggregate | 1.41992223 | 0.100000001 | 0.100000001 |
| Newest flat, ridge | 1.41992223 | 0.100000001 | 0.258628666 |
| Newest flat, rill | 1.41992223 | 0.100000001 | 0.258628666 |

RESUP shifts the prior flat stock to an older slot when the addition starts. At exit, the new slot's aggregate falls short of its weighted spatial stock by 0.158628665 kg/m² (1,586.29 kg/ha). This equals the standing debit to single-precision rounding. On year 2/day 305, the weighted flat density is 0.104494423 kg/m² while the aggregate is 0.100000001 kg/m². The observed discrepancy is between representations at the operation boundary. Both runs report 0 mm cumulative runoff, with zero maximum daily difference across all 730 matched OFE/year/day WAT records.

## Reproduce

From wepp-forest-rs with a sibling Forest clone and GNU Fortran:

~~~sh
pkg=docs/work-packages/20261211_disturbed_residue_addition
scratch=$(mktemp -d)
git -C ../wepp-forest archive 67096e7c1 src fpm-src | tar -x -C "$scratch"
patch --fuzz=0 -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" "$scratch/decks"
~~~

The generator uses the committed agricultural management input archive, checks the first entering stocks, verifies aggregate consistency before each operation and checks both exiting spatial densities against the aggregate. It exits unsuccessfully on the affected revision. The instrumentation only records the production values.

At Rust revision `e73122e` the release executable rejects the deck with `unsupported residue management code 12 on day 305`. Reproduce with `cargo build --release --locked` and `target/release/wepp-forest-rs run "$scratch/decks/moldboard/runs/p2.run"`.

## Landed correction and Rust replay

Forest fix `4d0da82c7` landed on its remote default branch in merge `80d95df43a5d33c23a655382819515042f451c26`. Code 12 now incorporates the existing stocks using their own residue types, then places the added material in a fresh surface cohort. The work-package includes the archived inputs and a twelve-case production-routine probe covering one to three entering cohorts, asymmetric ridge/rill intensities and same-day removal. [Forest work-package](https://github.com/wepp-in-the-woods/wepp-forest/blob/80d95df43a5d33c23a655382819515042f451c26/docs/work-packages/20261211_disturbed_residue_addition/package.md)

The Rust continuous driver accepts code 12 in management versions 98.3 and later and uses the same disturbance-before-addition order. On OFE 1, year 1/day 305, the repaired Forest moldboard run reports 0.100000001 kg/m² for each of the new cohort's aggregate, ridge and rill densities. Total standing, flat and buried stocks after the addition are 0.00007166023, 0.124751233 and 2.24792385 kg/m². Rust matches each within 0.000001 kg/m². A third replay schedules a 50% surface pickup immediately after the addition. It halves the corrected flat stocks and preserves standing and buried mass.

| Full-period runoff over 730 OFE/year/day rows (mm) | Forest parent | Forest repair | Rust repair |
| --- | ---: | ---: | ---: |
| Zero residue intensities | 0 | 0 | 0 |
| Moldboard | 0 | 4.740465 | 4.7265995 |
| Moldboard then pickup | 0 | 5.595359 | 5.5813575 |

The largest daily increase over the Forest parent occurs on year 1/day 349, at 2.565093 mm for moldboard alone and 3.055410 mm with the pickup. The largest daily difference between repaired models occurs on year 2/day 32 for both treatments: 0.0136865 mm for moldboard alone (2.175372 Forest, 2.1616855 Rust), and 0.0131488 mm with pickup (2.539949 Forest, 2.5268002 Rust).

To verify, repeat the archive and trace build above with Forest revision `80d95df43` in a fresh scratch directory. Then run:

~~~sh
cargo test --workspace --locked
cargo build --release --locked
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" "$scratch/verified" --rust-binary target/release/wepp-forest-rs
~~~

The script checks native cohort placement and stock conservation, including RESUP's 0.00001 kg/m² initial buried slot. It checks all three Rust first-event stock totals and every daily key. The 25-deck agricultural replay and contour checks also pass.

**Maintenance.** Keep the cohort-order probe and same-day pickup replay with changes to residue addition.
