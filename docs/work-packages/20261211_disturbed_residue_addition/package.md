# Flat residue stock disagrees with its ridge and rill components after disturbed addition

**Confirmed Forest defect.** On default commit `67096e7c19164fe97ec243251838185fad00b65c`, DECOMP operation 12 (residue addition with disturbance) assigns the added mass to the newest cohort. It then lowers the standing stock and adds the flattened amount to both spatial densities, RIGRM and RILRM. It leaves the cohort's aggregate flat density, RMOGT, at the addition amount. The invariant at the end of the operation is `RMOGT = w * RIGRM + (1 - w) * RILRM`, where `w` is the ridge area fraction. The two spatial densities are expressed per unit area of their respective surfaces.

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

**Next action.** On repair authorization, verify the documented disturbance-before-addition order, cohort ownership, and aggregate versus spatial mass before another same-day operation can consume the stocks. Review the Rust equivalent.
