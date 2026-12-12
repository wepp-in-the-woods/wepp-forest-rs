# Shed soybean leaves remain in live canopy interception

**Confirmed Forest defect.** In the seven-year conventional-tillage corn, soybean, wheat and alfalfa rotation, GROW credits shed shoots to flat residue and debits the standing crop’s dry mass (VDMT). Its cropland senescence path carries the pre-shedding live mass (TLIVE) into IDAT, which uses that mass for canopy interception. Live shoots available to intercept water cannot exceed the total shoot dry matter still on the plant.

## First transition and first wet day

Forest `95af34ce2c35760add813331af639ec26dd2fbca`, Rust `2f09162741c2835bf15b522788e365ffeee08a6b`. The full run starts on day one with the archived soil 7778, climate, original sidecars and hourly water balance.

| OFE 1, calendar year 2, Julian day 251, soybean type 3 | kg/m² |
| --- | ---: |
| Entering shoot dry mass and live mass | 0.886479974 each |
| Dry mass transferred to surface residue | 0.0393217206 |
| Remaining shoot dry mass | 0.847158253 |
| Live mass retained for interception | 0.886479974 |

This is the first positive senescence transfer in the replay. The new cohort’s ridge and rill stocks each receive 0.0393217206 kg/m² of their respective area. The weighted field-average stock is also 0.0393217206 kg/m².

On day 254, the first wet day after shedding, IDAT receives 2.70 mm of rain, canopy fraction 0.807018757, TLIVE of 0.886479974 kg/m² and VDMT of 0.768514812 kg/m². Its canopy storage request is **2.11968832 mm**. Even if all remaining shoots were live, the maximum request at that cover would be **2.10916984 mm**. This comparison uses the native 8,000 kg/ha input cap and the native quadratic. For a shoot mass in kg/m², set `x = min(8000, mass * 10000)`. The request in mm is `cover * (0.000627*x - 3.73349e-8*x*x)`. These are capacities before allocation.

## Reproduction

From this Rust checkout with a sibling Forest clone, GNU Fortran, make and Python:

~~~sh
scratch=$(mktemp -d)
pkg=docs/work-packages/20261211_mixed_residue_decay
git -C ../wepp-forest archive 95af34ce2 src fpm-src "$pkg" docs/work-packages/20261211_ag_chisel_schedule/chisel.zip | tar -x -C "$scratch"
patch -d "$scratch" -p1 < docs/work-packages/20261211_senescent_canopy_mass/trace.diff
make -C "$scratch/src" -j4 wepp_hill
python3 "$scratch/$pkg/replay.py" "$scratch/src/wepp_hill" "$scratch/deck"
rg -m 1 '^ ENTER' "$scratch/deck/native.log"
rg -m 1 '^ SHED' "$scratch/deck/native.log"
rg -m 1 '^ CAPACITY' "$scratch/deck/native.log"
~~~

ENTER reports year, day, OFE, crop type, entering VDMT and TLIVE. SHED reports those four identifiers followed by entering VDMT, remaining VDMT, retained TLIVE, shed mass, and the resulting rill, ridge and area-weighted flat stocks. CAPACITY reports year, day, OFE, rain (m), cover fraction, TLIVE, VDMT and native canopy request (m). The trace only reads production state.

## Comparison and next action

The seven-year replays match 2,556 rows by OFE, calendar year and Julian day. Total runoff is 154.57667648 mm in Forest and 156.86477946 mm in Rust. Native WAT reports runoff in mm with seven fractional digits in scientific notation. The largest daily difference is on year 3/day 318, at 0 and 3.4556673 mm respectively. Both models receive 10.50 mm of melt on that day. Entering event conductivity differs, at 2.03189146e-8 m/s in Forest and 6.5549646e-9 m/s in Rust. The contribution of senescence to that difference remains unmeasured.

Rust’s annual senescence branch in src/continuous/annual.rs makes the same transfer to flat residue while retaining live_mass. The perennial implementation also retains the live stock during shedding. The dated evidence above establishes the soybean case. The hunt stopped at native confirmation. The next action is an authorized Forest repair with a bounded stock regression, Rust verification and a parent-to-corrected deck replay.
