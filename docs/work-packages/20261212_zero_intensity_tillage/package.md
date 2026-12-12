# Ordinary tillage buries residue at zero incorporation intensity

**Closed.** The parent behavior below is preserved as a regression.

**Parent evidence.** Forest `c2f5fc1ab7ae4504a11569ed9323f8a7cf3cb9ce` and Rust `aeae5f137b45386fd8beae7b436f4cf38afaa1b4` move surface mulch to the buried pool during an ordinary implement pass with zero ridge and rill residue intensity. A zero-intensity pass must preserve each incoming surface density and the buried stock through residue incorporation.

## First reproducible event

Replay the archived two-year corn/soybean fall moldboard rotation from day 1. Both decks place 1.4 kg/m² of flat soybean mulch on OFE 1 on year 1/day 305. The implement deck follows the addition with an ordinary code-4 pass on the same date, at 0.05 m depth with all four residue intensity inputs zero. The control omits that pass. Soil, climate, sidecars, hourly water balance and preceding history match. This is a controlled variation of the archived management.

The trace brackets the cohort-specific conversion from mass to cover and back in production DECOMP. Both the incoming ridge and rill densities are 1.39999998 kg/m². Both intensities actually passed to the calculation are zero.

| Soybean cohort (kg/m²) | Entering incorporation | Exiting incorporation |
| --- | ---: | ---: |
| Ridge surface | 1.39999998 | 1.32841706 |
| Rill surface | 1.39999998 | 1.32841706 |
| Buried | 0.00001000 | 0.071592927 |

The ridge and rill are densities on their respective areas. Their common decline represents one field-scale transfer of 0.0715829 kg/m² (716 kg/ha). The stock sum is conserved, but the transfer violates the zero-intensity condition. With the soybean cover coefficient of 5.2 m²/kg, the entering cover exceeds 0.999. DECOMP caps cover at 0.999 before inverting it to recover mass, even at zero intensity. The cap therefore sets an artificial upper bound near 1.3284 kg/m². Ordinary implements take this path independently for ridge and rill.

Rust's `continuous::tillage::mix` applies the same cap. In the release replay, the additional pass reduces aggregate flat mass from 2.885534 to 2.8139513 kg/m² and increases buried mass from 0.62851226 to 0.70009506 kg/m². Standing mass remains 0.15870032 kg/m². On each deck both models return zero total runoff and zero maximum absolute daily difference across 730 matched OFE/year/day rows. Forest WAT prints Q in scientific notation with seven decimal places. Rust emits decimal f32 values.

## Reproduce

From the Rust repository root, with a sibling Forest clone containing the indicated revision:

~~~sh
pkg=docs/work-packages/20261212_zero_intensity_tillage
scratch=$(mktemp -d)
git -C ../wepp-forest archive c2f5fc1ab src fpm-src | tar -x -C "$scratch"
patch --fuzz=0 -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" clean
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
cargo build --release --locked
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" target/release/wepp-forest-rs "$scratch/decks"
~~~

The replay preserves both decks and logs and exits with “Zero residue intensity changed surface or buried soybean mass” on the affected Forest revision.

## Repair and verification

Forest fix `da2ebd3d4` and merge `1f08c29e1ec50c2da42194d01b4a4cbf4e110866` introduce the same remaining-mass equation as the Rust repair based on `a39d1fa`. Both use the entering mass verbatim for zero intensity and compute positive-intensity burial from the area-weighted difference on each surface. The bounded regressions exercise 32 ridge/rill combinations, including small positive incorporation at high cover. The Forest work-package contains its own archive, both trace patches, a parent-failing routine probe and a paired-deck replay that checks the Rust stocks. [Forest work-package](https://github.com/wepp-in-the-woods/wepp-forest/tree/1f08c29e1ec50c2da42194d01b4a4cbf4e110866/docs/work-packages/20261212_zero_intensity_tillage)

On the repaired deck both Forest surface densities remained 1.39999998 kg/m², and the buried soybean stock remained 0.00001000 kg/m². Rust reports the same aggregate flat stock (2.8855343 kg/m²) and buried stock (0.62851208 kg/m²) with or without the extra pass. Both two-year runoff totals and largest daily differences remain zero across 730 matched OFE/year/day rows per variant. All 231 locked workspace tests, 25 release agricultural replays, harvest checks and contour checks passed. Retain the paired replay when revising residue mixing.
