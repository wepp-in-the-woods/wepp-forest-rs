# Established winter-wheat shoots omitted from interception at initialization

**Confirmed Forest defect.** At Forest `896d084521059f09261523f895a82ea7ef937942`, INIT1 calls INITGR for an established annual canopy. INITGR derives living shoot dry mass (VDMT), height and leaf area from the initial cover. TLIVE, the stock IDAT uses for cropland interception, retains the zero set by INIDAT. Subsequent growth adds only new shoots to this stock.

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

The script checks the complete OFE/year/day key set, saves both models' inputs and outputs, and exits with “Initialized live shoots are missing from canopy interception” on the affected Forest revision. On repair authorization, test the first wet event and a bare-canopy control, and review the established perennial initialization separately.
