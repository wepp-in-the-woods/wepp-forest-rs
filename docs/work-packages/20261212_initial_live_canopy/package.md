# Established winter-wheat shoots omitted from interception at initialization

**Closed.** The original failure follows. At Forest `896d084521059f09261523f895a82ea7ef937942`, INIT1 calls INITGR for an established annual canopy. INITGR derives living shoot dry mass (VDMT), height and leaf area from the initial cover. TLIVE, the stock IDAT uses for cropland interception, retains the zero set by INIDAT. Subsequent growth adds only new shoots to this stock.

## Reproducible input and first failure

Use the archived, unmodified continuous no-till winter wheat management with the agricultural donor climate, slope, version 7778 soil and all sidecars. Run its one-year rotation from January 1 with the donor hourly water balance. It starts with an established autumn planting, cover 0.20 and crop cover coefficient 5.2. The management defines separate residue stocks. INITGR calculates living crop tissue from the canopy as −ln(1 − cover)/5.2.

| Production routine and date, OFE 1 | Cover | Shoot dry mass (kg/m²) | Interception live mass (kg/m²) |
| --- | ---: | ---: | ---: |
| INIT1 on initialization | 0.200000003 | 0.0429122187 | 0 |
| IDAT, simulation year 1/day 6 | 0.199973941 | 0.0429122187 | 0 |

The first IDAT event receives 2.60000001 mm of snowmelt and zero rain. At that call, cover is positive and shoot dry mass still equals its initial value. IDAT's cropland equation with this live tissue gives a **plant interception capacity of 0.05243008 mm**. Forest requests zero. This calculation uses the same event cover and converts shoot mass to kg/ha before evaluating the polynomial. Residue has its own interception calculation.

At Rust `05a83615dd385df270af7934414d8ebc4532c1dd`, Annual::establish initializes the plant mass and leaves Annual::live_mass at its default zero. The event driver uses the latter for crop interception. Its day 6 trace reports the same canopy (0.19997394) and shoot stock (0.04291222 kg/m²). The trace's interception total includes residue.

The complete 365-day comparison yields 7.5341585 mm of Forest runoff and 7.5278023 mm of Rust runoff. The largest absolute daily gap is 0.0034157 mm on OFE 1, year 1/day 25 (Forest 0.6869675, Rust 0.6835518). Forest WAT prints seven fractional digits in scientific notation; Rust prints decimal f32. These totals characterize the affected revisions. Both share the initialization omission.

## Reproduction

From the Rust repository root, using a sibling Forest checkout containing the indicated commit:

~~~sh
pkg=docs/work-packages/20261212_initial_live_canopy
scratch=$(mktemp -d)
git -C ../wepp-forest archive 896d08452 src fpm-src | tar -x -C "$scratch"
patch --fuzz=0 -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" clean
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
cargo build --release --locked
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" target/release/wepp-forest-rs "$scratch/deck"
~~~

The script checks the complete OFE/year/day key set, saves both models' inputs and outputs, and exits with “Initialized live shoots are missing from canopy interception” on the affected Forest revision.

## Verified repair

Forest fix `6329a1f62`, merge `058449198dc5358df7c519553053135babc36bc3`. To replay the repair, substitute that merge revision for the parent in the command above. INITGR now initializes TLIVE from VDMT whenever it initializes shoots from canopy cover. Its work package of the same name contains a standalone management and donor deck, a bounded production INITGR reproducer for annual and perennial canopies, and a zero-cover control. The production probe fails on parent 896d08452 and passes with the correction.

In the wheat replay, initialized live mass and the mass entering IDAT on day 6 both equal 0.0429122187 kg/m². IDAT computes 0.0524300813 mm of canopy capacity (independent value 0.0524300766 mm). With zero initial canopy all three quantities are zero, and the native parent and repair have byte-identical standard output. Add `--bare` to the reproduction command to run that control.

Rust initializes its interception mass for an established annual and growing perennial. A fixed perennial canopy now uses its initialized shoot mass and the same evaporation and carryover accounting as the growing canopy. Soil supplies only the remaining transpiration demand. Two full-model Rust tests use values measured from repaired native Forest. For the three-year P1 perennial, year-end soil water is 16.69, 17.06 and 17.87 mm. The warm first-storm variant produces 31.425 mm of runoff with an 81.420 mm/h peak.

| No-till winter wheat, 365 OFE-days | Parent runoff (mm) | Repaired runoff (mm) | Largest daily change, year 1/day 22 (mm) |
| --- | ---: | ---: | --- |
| Forest | 7.5341585 | 7.4478210 | 1.580500 → 1.536486 |
| Rust | 7.5278023 | 7.4414209 | 1.5775588 → 1.5335618 |

Among all 25 archived managements, Forest runoff changed on the three winter-wheat schedules only. Rust passed all 236 workspace tests, all 25 schedule and harvest checks, and the contour check. Retain the first-event stock and bare-canopy controls when changing growth initialization or interception.

The Forest P59 hourly lateral-flow regression records the changed entering soil stock after ten days of initialized canopy interception. Hour 13 of January 11 still draws its entire 0.00753106315 mm demand from layer 6.

The Forest suite initially reported six failures and three setup errors. After updating the P59 operand check, that test passed. The other five failures and three errors matched the parent suite (GRNA ponding, percolation guard, two zero-duration checks, roads accounting and three dry-node storage cases). Both host smoke tests, the ablation artifact check and all 34 hillslope watchlist cases passed.
